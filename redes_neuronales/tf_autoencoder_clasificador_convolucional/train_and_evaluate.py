"""
Trabajo Final Integrador - Redes Neuronales 2026
Autoencoder Convolucional Profundo y Clasificación Supervisada en Fashion-MNIST.

Correcciones aplicadas manteniendo la arquitectura de la Guía 12:
1. Evaluación limpia al cierre de cada época en modo `.eval()` mediante
   `eval_train_loader` (`shuffle=False`), eliminando el sesgo de Dropout activo
   y pesos variables durante el entrenamiento (Guías 10, 11 y 12).
2. Barrido real sobre el conjunto de validación de la dimensión latente
   (`latent_dim` in {32, 64, 128}) para justificar empíricamente `z = 128`.
3. Encapsulamiento de `train()` en `ConvClassifier` para mantener el encoder
   congelado siempre en modo `.eval()`.
4. Selección de punto de control (`best_epoch`) por mínima pérdida de validación,
   con todas las métricas en `results_summary.json` alineadas a `best_epoch`.
5. Umbral estricto `>= 0.05` en las matrices de confusión normalizadas y mayor
   legibilidad en títulos, ejes y leyendas (300 DPI).
"""

import copy
import json
import os
import random
import time
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms


# =============================================================================
# 1. Configuración de reproducibilidad, dispositivo e hiperparámetros
# =============================================================================
SEED = 42
BATCH_SIZE = 100
LATENT_DIMS_SWEEP = [32, 64, 128]
SELECTED_LATENT_DIM = 128
DROPOUT_P = 0.2
AE_EPOCHS = 12
CLF_EPOCHS = 12
AE_LR = 0.001
CLF_LR_STD = 0.001
CLF_LR_FINETUNE = 0.0008
CONFUSION_THRESHOLD = 0.05

CLASS_NAMES = [
    "T-shirt/top", "Trouser", "Pullover", "Dress", "Coat",
    "Sandal", "Shirt", "Sneaker", "Bag", "Ankle boot"
]
SHORT_CLASSES = [
    "T-shirt", "Trouser", "Pullover", "Dress", "Coat",
    "Sandal", "Shirt", "Sneaker", "Bag", "Ankle boot"
]


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


# =============================================================================
# 2. Carga y partición reproducible de Fashion-MNIST
# =============================================================================
def get_dataloaders(batch_size: int = BATCH_SIZE, seed: int = SEED):
    # Normalización en [0, 1] requerida para la salida Sigmoid del decoder (Guía 12)
    transform = transforms.ToTensor()

    train_val_dataset = datasets.FashionMNIST(
        root="./data", train=True, download=True, transform=transform
    )
    test_dataset = datasets.FashionMNIST(
        root="./data", train=False, download=True, transform=transform
    )

    generator = torch.Generator().manual_seed(seed)
    train_dataset, valid_dataset = random_split(
        train_val_dataset, [50000, 10000], generator=generator
    )

    loader_gen = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(
        train_dataset, batch_size=batch_size, shuffle=True, generator=loader_gen
    )
    # Loader determinístico sin mezcla para evaluar Train en modo .eval()
    eval_train_loader = DataLoader(
        train_dataset, batch_size=batch_size, shuffle=False
    )
    valid_loader = DataLoader(
        valid_dataset, batch_size=batch_size, shuffle=False
    )
    test_loader = DataLoader(
        test_dataset, batch_size=batch_size, shuffle=False
    )
    return train_loader, eval_train_loader, valid_loader, test_loader, test_dataset


# =============================================================================
# 3. Arquitecturas (Guía 12: DeepConvEncoder, DeepConvDecoder, ConvClassifier)
# =============================================================================
class DeepConvEncoder(nn.Module):
    def __init__(self, latent_dim: int = 128, p: float = DROPOUT_P):
        super().__init__()
        self.conv = nn.Sequential(
            # (B, 1, 28, 28) -> (B, 16, 14, 14)
            nn.Conv2d(1, 16, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.Dropout(p),
            # (B, 16, 14, 14) -> (B, 32, 7, 7)
            nn.Conv2d(16, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Dropout(p),
        )
        self.fc = nn.Sequential(
            nn.Flatten(),
            nn.Linear(32 * 7 * 7, latent_dim),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.fc(self.conv(x))


class DeepConvDecoder(nn.Module):
    def __init__(self, latent_dim: int = 128, p: float = DROPOUT_P):
        super().__init__()
        self.fc = nn.Sequential(
            nn.Linear(latent_dim, 32 * 7 * 7),
            nn.ReLU(inplace=True),
            nn.Unflatten(1, (32, 7, 7)),
        )
        self.deconv = nn.Sequential(
            # (B, 32, 7, 7) -> (B, 16, 14, 14)
            nn.ConvTranspose2d(
                32, 16, kernel_size=3, stride=2, padding=1, output_padding=1
            ),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.Dropout(p),
            # (B, 16, 14, 14) -> (B, 1, 28, 28)
            nn.ConvTranspose2d(
                16, 1, kernel_size=3, stride=2, padding=1, output_padding=1
            ),
            nn.Sigmoid(),
        )

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        return self.deconv(self.fc(z))


class DeepConvAutoencoder(nn.Module):
    def __init__(self, latent_dim: int = 128, p: float = DROPOUT_P):
        super().__init__()
        self.encoder = DeepConvEncoder(latent_dim=latent_dim, p=p)
        self.decoder = DeepConvDecoder(latent_dim=latent_dim, p=p)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decoder(self.encoder(x))


class ClassifierHead(nn.Module):
    def __init__(self, latent_dim: int = 128, p: float = DROPOUT_P):
        super().__init__()
        self.head = nn.Sequential(
            nn.Dropout(p),
            nn.Linear(latent_dim, 64),
            nn.ReLU(inplace=True),
            nn.Dropout(p),
            nn.Linear(64, 10),
        )

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        return self.head(z)


class ConvClassifier(nn.Module):
    def __init__(
        self,
        encoder: DeepConvEncoder,
        classifier_head: ClassifierHead,
        freeze_encoder: bool = False,
    ):
        super().__init__()
        self.encoder = encoder
        self.classifier = classifier_head
        self.freeze_encoder = freeze_encoder
        for param in self.encoder.parameters():
            param.requires_grad = not freeze_encoder

    def train(self, mode: bool = True):
        super().train(mode)
        if self.freeze_encoder:
            # Mantiene BatchNorm y Dropout del encoder congelados en modo evaluación
            self.encoder.eval()
        return self

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.freeze_encoder:
            with torch.no_grad():
                z = self.encoder(x)
        else:
            z = self.encoder(x)
        return self.classifier(z)


def count_params(model: nn.Module) -> Dict[str, int]:
    return {
        "total": sum(p.numel() for p in model.parameters()),
        "trainable": sum(p.numel() for p in model.parameters() if p.requires_grad),
    }


def init_kaiming(module: nn.Module) -> None:
    for m in module.modules():
        if isinstance(m, (nn.Conv2d, nn.Linear)):
            nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            if m.bias is not None:
                nn.init.constant_(m.bias, 0)
        elif isinstance(m, nn.BatchNorm2d):
            nn.init.constant_(m.weight, 1)
            nn.init.constant_(m.bias, 0)


# =============================================================================
# 4. Funciones de evaluación y entrenamiento en modo .eval()
# =============================================================================
@torch.no_grad()
def evaluate_autoencoder(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
) -> float:
    model.eval()
    total_loss = 0.0
    total_samples = 0
    for imgs, _ in dataloader:
        imgs = imgs.to(device)
        recon = model(imgs)
        loss = criterion(recon, imgs)
        total_loss += loss.item() * imgs.size(0)
        total_samples += imgs.size(0)
    return total_loss / total_samples


def train_autoencoder(
    latent_dim: int,
    epochs: int,
    train_loader: DataLoader,
    eval_train_loader: DataLoader,
    valid_loader: DataLoader,
    device: torch.device,
    lr: float = AE_LR,
) -> Tuple[DeepConvAutoencoder, Dict]:
    set_seed(SEED)
    model = DeepConvAutoencoder(latent_dim=latent_dim, p=DROPOUT_P).to(device)
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    history = {"train_loss": [], "valid_loss": []}
    best_val_loss = float("inf")
    best_epoch = 1
    best_state = copy.deepcopy(model.state_dict())

    t0 = time.time()
    for epoch in range(1, epochs + 1):
        model.train()
        for imgs, _ in train_loader:
            imgs = imgs.to(device)
            optimizer.zero_grad()
            recon = model(imgs)
            loss = criterion(recon, imgs)
            loss.backward()
            optimizer.step()

        # Evaluación consistente al fin de la época con Dropout desactivado
        train_loss = evaluate_autoencoder(model, eval_train_loader, criterion, device)
        val_loss = evaluate_autoencoder(model, valid_loader, criterion, device)
        history["train_loss"].append(train_loss)
        history["valid_loss"].append(val_loss)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

        print(
            f"[AE z={latent_dim:3d}] Época {epoch:2d}/{epochs} | "
            f"Train MSE (.eval): {train_loss:.5f} | Val MSE: {val_loss:.5f}"
        )

    elapsed = time.time() - t0
    model.load_state_dict(best_state)
    summary = {
        "latent_dim": latent_dim,
        "epochs": epochs,
        "best_epoch": best_epoch,
        "train_loss_at_best": float(history["train_loss"][best_epoch - 1]),
        "valid_loss_at_best": float(best_val_loss),
        "final_train_loss": float(history["train_loss"][-1]),
        "final_valid_loss": float(history["valid_loss"][-1]),
        "elapsed_sec": round(elapsed, 2),
        "params": count_params(model),
        "history": history,
    }
    return model, summary


@torch.no_grad()
def evaluate_classifier(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    return_preds: bool = False,
):
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    all_targets: List[np.ndarray] = []
    all_preds: List[np.ndarray] = []

    for imgs, labels in dataloader:
        imgs, labels = imgs.to(device), labels.to(device)
        logits = model(imgs)
        loss = criterion(logits, labels)
        preds = logits.argmax(dim=1)
        total_loss += loss.item() * imgs.size(0)
        correct += (preds == labels).sum().item()
        total += labels.size(0)
        if return_preds:
            all_targets.append(labels.cpu().numpy())
            all_preds.append(preds.cpu().numpy())

    avg_loss = total_loss / total
    avg_acc = correct / total
    if return_preds:
        return avg_loss, avg_acc, np.concatenate(all_targets), np.concatenate(all_preds)
    return avg_loss, avg_acc


def compute_confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    mat = np.zeros((10, 10), dtype=float)
    for t, p in zip(y_true, y_pred):
        mat[int(t), int(p)] += 1.0
    return mat / mat.sum(axis=1, keepdims=True)


def train_classifier_scheme(
    scheme_name: str,
    pretrained_encoder_state: Dict | None,
    encoder_init: str,
    freeze_encoder: bool,
    epochs: int,
    lr: float,
    train_loader: DataLoader,
    eval_train_loader: DataLoader,
    valid_loader: DataLoader,
    test_loader: DataLoader,
    device: torch.device,
):
    print(f"\n--- Iniciando: {scheme_name} (lr={lr}, freeze={freeze_encoder}) ---")
    set_seed(SEED)

    enc = DeepConvEncoder(latent_dim=SELECTED_LATENT_DIM, p=DROPOUT_P)
    if encoder_init == "pretrained" and pretrained_encoder_state is not None:
        enc.load_state_dict(copy.deepcopy(pretrained_encoder_state))
    elif encoder_init == "random":
        init_kaiming(enc)

    head = ClassifierHead(latent_dim=SELECTED_LATENT_DIM, p=DROPOUT_P)
    model = ConvClassifier(enc, head, freeze_encoder=freeze_encoder).to(device)

    criterion = nn.CrossEntropyLoss()
    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.Adam(trainable_params, lr=lr)

    history = {
        "train_loss": [], "train_acc": [],
        "valid_loss": [], "valid_acc": [],
    }
    best_val_loss = float("inf")
    best_epoch = 1
    best_model_weights = copy.deepcopy(model.state_dict())

    for epoch in range(1, epochs + 1):
        t0 = time.time()
        model.train()
        for imgs, labels in train_loader:
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(imgs)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

        # Evaluación limpia de Train y Validación al cierre de la época (.eval())
        train_loss, train_acc = evaluate_classifier(
            model, eval_train_loader, criterion, device
        )
        val_loss, val_acc = evaluate_classifier(
            model, valid_loader, criterion, device
        )

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["valid_loss"].append(val_loss)
        history["valid_acc"].append(val_acc)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_epoch = epoch
            best_model_weights = copy.deepcopy(model.state_dict())

        dt = time.time() - t0
        print(
            f"Época {epoch:2d}/{epochs} | "
            f"TrL(.eval): {train_loss:.4f} TrAcc: {train_acc*100:.2f}% | "
            f"ValL: {val_loss:.4f} ValAcc: {val_acc*100:.2f}% ({dt:.1f}s)"
        )

    model.load_state_dict(best_model_weights)
    test_loss, test_acc, y_true, y_pred = evaluate_classifier(
        model, test_loader, criterion, device, return_preds=True
    )
    cmat = compute_confusion_matrix(y_true, y_pred)
    per_class_recall = {
        CLASS_NAMES[i]: round(float(cmat[i, i] * 100.0), 2) for i in range(10)
    }

    summary = {
        "best_epoch": best_epoch,
        "lr": lr,
        "freeze_encoder": freeze_encoder,
        "params": count_params(model),
        "train_loss_at_best": float(history["train_loss"][best_epoch - 1]),
        "train_acc_at_best": float(history["train_acc"][best_epoch - 1]),
        "valid_loss_at_best": float(history["valid_loss"][best_epoch - 1]),
        "valid_acc_at_best": float(history["valid_acc"][best_epoch - 1]),
        "test_loss": float(test_loss),
        "test_acc": float(test_acc),
        "final_epoch_train_loss": float(history["train_loss"][-1]),
        "final_epoch_train_acc": float(history["train_acc"][-1]),
        "final_epoch_valid_loss": float(history["valid_loss"][-1]),
        "final_epoch_valid_acc": float(history["valid_acc"][-1]),
        "per_class_recall_pct": per_class_recall,
    }
    print(
        f">> {scheme_name} | BestEp: {best_epoch} | "
        f"Train@best: {summary['train_acc_at_best']*100:.2f}% | "
        f"Val@best: {summary['valid_acc_at_best']*100:.2f}% | "
        f"TestAcc: {test_acc*100:.2f}% | TestLoss: {test_loss:.4f}"
    )

    return {
        "model": model,
        "history": history,
        "summary": summary,
        "cmat": cmat,
    }


# =============================================================================
# 5. Generación de gráficos de alta legibilidad (300 DPI)
# =============================================================================
SCHEME_COLORS = {
    "1. Pre-entrenado Congelado": "#1f77b4",
    "2. Scratch (Sin pre-entrenar)": "#2ca02c",
    "3. Fine-tuning Pre-entrenado": "#d62728",
    "4. Aleatorio Congelado": "#9467bd",
}

CURVE_LABELS = {
    "1. Pre-entrenado Congelado": "Esq. 1: Pre-ent. congelado",
    "2. Scratch (Sin pre-entrenar)": "Esq. 2: Scratch",
    "3. Fine-tuning Pre-entrenado": "Esq. 3: Fine-tuning",
    "4. Aleatorio Congelado": "Esq. 4: Aleatorio congelado",
}

CMAT_TITLES = {
    "1. Pre-entrenado Congelado": "1. Pre-entrenado congelado",
    "2. Scratch (Sin pre-entrenar)": "2. Scratch (desde cero)",
    "3. Fine-tuning Pre-entrenado": "3. Fine-tuning",
    "4. Aleatorio Congelado": "4. Aleatorio congelado",
}


def _configure_matplotlib_style() -> None:
    """Configura un estilo limpio y consistente para las figuras del informe."""
    plt.style.use(
        "seaborn-v0_8-whitegrid"
        if "seaborn-v0_8-whitegrid" in plt.style.available
        else "default"
    )


def _plot_mse_curve(ax, ae_history: Dict) -> None:
    """Dibuja la curva de evolución de MSE del autoencoder en un eje dado."""
    n_epochs = len(ae_history["train_loss"])
    ep_range = list(range(1, n_epochs + 1))
    ax.plot(
        ep_range, ae_history["train_loss"], "o-", color="#1f77b4",
        label="Entrenamiento (modo evaluación)", linewidth=2.1, markersize=5
    )
    ax.plot(
        ep_range, ae_history["valid_loss"], "s--", color="#ff7f0e",
        label="Validación", linewidth=2.1, markersize=5
    )
    ax.set_xticks(ep_range)
    ax.set_xlabel("Época", fontsize=11)
    ax.set_ylabel("Pérdida MSE", fontsize=11)
    ax.legend(fontsize=10, frameon=True, edgecolor="#cccccc")
    ax.tick_params(labelsize=9.5)
    ax.grid(True, linestyle="--", alpha=0.55)


def plot_autoencoder_figure(
    test_imgs: torch.Tensor,
    recons: torch.Tensor,
    ae_history: Dict,
    out_path: str = "graficos/fig1_autoencoder_reconstruccion.png",
) -> None:
    """Genera la figura compuesta de reconstrucciones y pérdida MSE del autoencoder."""
    _configure_matplotlib_style()
    fig = plt.figure(figsize=(13.5, 5.8), dpi=300)
    gs = fig.add_gridspec(3, 10, height_ratios=[0.72, 0.72, 1.55], hspace=0.22, wspace=0.08)

    for i in range(10):
        ax_orig = fig.add_subplot(gs[0, i])
        ax_orig.imshow(test_imgs[i].squeeze(), cmap="gray", vmin=0.0, vmax=1.0)
        ax_orig.set_title(SHORT_CLASSES[i], fontsize=9.8, fontweight="bold", pad=5)
        ax_orig.axis("off")
        if i == 0:
            ax_orig.text(
                -0.24, 0.5, "Original",
                transform=ax_orig.transAxes, fontsize=10.2, fontweight="bold",
                va="center", ha="center", rotation=90
            )

        ax_rec = fig.add_subplot(gs[1, i])
        ax_rec.imshow(recons[i].squeeze(), cmap="gray", vmin=0.0, vmax=1.0)
        ax_rec.axis("off")
        if i == 0:
            ax_rec.text(
                -0.24, 0.5, "Reconstruida",
                transform=ax_rec.transAxes, fontsize=10.2, fontweight="bold",
                va="center", ha="center", rotation=90
            )

    ax_loss = fig.add_subplot(gs[2, :])
    _plot_mse_curve(ax_loss, ae_history)
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Guardado: {out_path}")


def plot_learning_curves(
    all_results: Dict[str, Dict],
    out_path: str = "graficos/fig2_curvas_aprendizaje_comparadas.png",
) -> None:
    """Genera las curvas comparadas de pérdida y exactitud para los cuatro esquemas."""
    _configure_matplotlib_style()
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)
    first_hist = next(iter(all_results.values()))["history"]
    ep_range = list(range(1, len(first_hist["valid_loss"]) + 1))

    for name, res in all_results.items():
        hist = res["history"]
        lbl = CURVE_LABELS[name]
        c = SCHEME_COLORS[name]
        axes[0].plot(ep_range, hist["valid_loss"], "-", marker="o", markersize=4.2, label=f"{lbl} (Val)", color=c, linewidth=2.0)
        axes[0].plot(ep_range, hist["train_loss"], "--", alpha=0.80, label=f"{lbl} (Train)", color=c, linewidth=1.55)

        axes[1].plot(ep_range, [a * 100 for a in hist["valid_acc"]], "-", marker="s", markersize=4.2, color=c, linewidth=2.0)
        axes[1].plot(ep_range, [a * 100 for a in hist["train_acc"]], "--", alpha=0.80, color=c, linewidth=1.55)

    axes[0].set_title("(a) Pérdida (entropía cruzada)", fontsize=11.5, fontweight="bold", pad=8)
    axes[0].set_xlabel("Época", fontsize=11)
    axes[0].set_ylabel("Pérdida", fontsize=11)
    axes[0].set_xticks(ep_range)
    axes[0].tick_params(labelsize=9.5)
    axes[0].grid(True, linestyle="--", alpha=0.55)

    axes[1].set_title("(b) Exactitud (%)", fontsize=11.5, fontweight="bold", pad=8)
    axes[1].set_xlabel("Época", fontsize=11)
    axes[1].set_ylabel("Exactitud (%)", fontsize=11)
    axes[1].set_xticks(ep_range)
    axes[1].tick_params(labelsize=9.5)
    axes[1].grid(True, linestyle="--", alpha=0.55)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07),
        ncol=4, fontsize=9.0, frameon=True, edgecolor="#bbbbbb"
    )
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Guardado: {out_path}")


def plot_confusion_matrices(
    all_results: Dict[str, Dict],
    out_path: str = "graficos/fig3_matrices_confusion_test.png",
) -> Dict[str, List[List[float]]]:
    """Genera las cuatro matrices de confusión normalizadas por fila sobre test."""
    _configure_matplotlib_style()
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 12.0), dpi=300)
    axes = axes.flatten()
    cmat_dict = {}
    im = None

    for idx, (name, res) in enumerate(all_results.items()):
        ax = axes[idx]
        cmat = np.asarray(res["cmat"], dtype=float)
        cmat_dict[name] = np.round(cmat, 4).tolist()
        im = ax.imshow(cmat, cmap="Blues", vmin=0.0, vmax=1.0)
        ax.grid(False)
        # Bordes sutiles entre celdas sin cruzar sobre las cifras centrales
        ax.set_xticks(np.arange(-0.5, 10, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, 10, 1), minor=True)
        ax.grid(which="minor", color="#dce3ec", linestyle="-", linewidth=0.55)
        ax.tick_params(which="minor", bottom=False, left=False)

        test_acc = res["summary"]["test_acc"] * 100.0
        ax.set_title(
            f"{CMAT_TITLES[name]}\n(test: {test_acc:.2f}%)",
            fontsize=12.0, fontweight="bold", pad=8
        )
        ax.set_xticks(range(10))
        ax.set_yticks(range(10))
        ax.set_xticklabels(SHORT_CLASSES, rotation=42, ha="right", fontsize=10.0)
        ax.set_yticklabels(SHORT_CLASSES, fontsize=10.0)
        if idx // 2 == 1:
            ax.set_xlabel("Clase predicha", fontsize=11)
        if idx % 2 == 0:
            ax.set_ylabel("Clase real", fontsize=11)

        for i in range(10):
            for j in range(10):
                val = cmat[i, j]
                if val >= CONFUSION_THRESHOLD:
                    color = "white" if val >= 0.50 else "#111111"
                    ax.text(
                        j, i, f"{val:.2f}", ha="center", va="center",
                        color=color, fontsize=9.2,
                        fontweight="bold" if i == j else "normal"
                    )

    fig.subplots_adjust(right=0.89, hspace=0.33, wspace=0.25)
    cbar_ax = fig.add_axes([0.92, 0.14, 0.022, 0.72])
    cbar = fig.colorbar(im, cax=cbar_ax)
    cbar.set_label("Proporción normalizada por fila", fontsize=11)
    cbar.ax.tick_params(labelsize=10)

    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Guardado: {out_path}")
    return cmat_dict


def generate_figures(
    autoencoder: DeepConvAutoencoder,
    ae_history: Dict,
    all_results: Dict[str, Dict],
    test_dataset: datasets.FashionMNIST,
    device: torch.device,
) -> Dict[str, List[List[float]]]:
    os.makedirs("graficos", exist_ok=True)
    autoencoder.eval()
    found_imgs = {}
    for img, lbl in test_dataset:
        if lbl not in found_imgs:
            found_imgs[lbl] = img
        if len(found_imgs) == 10:
            break

    test_imgs = torch.stack([found_imgs[c] for c in range(10)]).to(device)
    with torch.no_grad():
        recons = autoencoder(test_imgs).cpu()
    test_imgs = test_imgs.cpu()

    plot_autoencoder_figure(test_imgs, recons, ae_history)
    plot_learning_curves(all_results)
    return plot_confusion_matrices(all_results)


# =============================================================================
# 6. Flujo Experimental Completo
# =============================================================================
def main() -> None:
    set_seed(SEED)
    device = get_device()
    print(f"Dispositivo de cómputo: {device}")

    train_loader, eval_train_loader, valid_loader, test_loader, test_dataset = get_dataloaders()
    print(f"Train: {len(train_loader.dataset)} | Valid: {len(valid_loader.dataset)} | Test: {len(test_dataset)}")

    # 1A. Barrido real de dimensión latente en validación (z = 32, 64, 128)
    print("\n" + "=" * 72)
    print("1A. BARRIDO DE DIMENSIÓN LATENTE SOBRE VALIDACIÓN (z = 32, 64, 128)")
    print("=" * 72)
    ae_sweep = {}
    selected_ae_model = None
    selected_ae_summary = None

    for z_dim in LATENT_DIMS_SWEEP:
        ae_mod, ae_sum = train_autoencoder(
            latent_dim=z_dim,
            epochs=AE_EPOCHS,
            train_loader=train_loader,
            eval_train_loader=eval_train_loader,
            valid_loader=valid_loader,
            device=device,
            lr=AE_LR,
        )
        ae_sweep[f"z_{z_dim}"] = {
            "latent_dim": z_dim,
            "epochs": AE_EPOCHS,
            "best_epoch": ae_sum["best_epoch"],
            "train_loss_at_best": round(ae_sum["train_loss_at_best"], 5),
            "valid_loss_at_best": round(ae_sum["valid_loss_at_best"], 5),
            "params_total": ae_sum["params"]["total"],
        }
        if z_dim == SELECTED_LATENT_DIM:
            selected_ae_model = ae_mod
            selected_ae_summary = ae_sum

    assert selected_ae_model is not None and selected_ae_summary is not None
    ae_test_mse = evaluate_autoencoder(selected_ae_model, test_loader, nn.MSELoss(), device)
    selected_ae_summary["test_loss"] = float(ae_test_mse)
    print(
        f"\n>> AE Seleccionado (z={SELECTED_LATENT_DIM}) | BestEp: {selected_ae_summary['best_epoch']} | "
        f"Val MSE: {selected_ae_summary['valid_loss_at_best']:.5f} | Test MSE: {ae_test_mse:.5f}"
    )

    pretrained_encoder_state = copy.deepcopy(selected_ae_model.encoder.state_dict())

    # 2. Comparación de los 4 esquemas de clasificación
    print("\n" + "=" * 72)
    print("2. COMPARACIÓN SISTEMÁTICA DE LOS CUATRO ESQUEMAS")
    print("=" * 72)

    schemes_cfg = [
        ("1. Pre-entrenado Congelado", "pretrained", True, CLF_LR_STD),
        ("2. Scratch (Sin pre-entrenar)", "random", False, CLF_LR_STD),
        ("3. Fine-tuning Pre-entrenado", "pretrained", False, CLF_LR_FINETUNE),
        ("4. Aleatorio Congelado", "random", True, CLF_LR_STD),
    ]

    all_results = {}
    for name, init_mode, freeze, lr in schemes_cfg:
        all_results[name] = train_classifier_scheme(
            scheme_name=name,
            pretrained_encoder_state=pretrained_encoder_state,
            encoder_init=init_mode,
            freeze_encoder=freeze,
            epochs=CLF_EPOCHS,
            lr=lr,
            train_loader=train_loader,
            eval_train_loader=eval_train_loader,
            valid_loader=valid_loader,
            test_loader=test_loader,
            device=device,
        )

    # 3. Generación de gráficos
    cmat_dict = generate_figures(
        selected_ae_model,
        selected_ae_summary["history"],
        all_results,
        test_dataset,
        device,
    )

    with open("confusion_matrices.json", "w", encoding="utf-8") as f:
        json.dump(cmat_dict, f, indent=4, ensure_ascii=False)
    print("Guardado: confusion_matrices.json")

    summary_data = {
        "seed": SEED,
        "batch_size": BATCH_SIZE,
        "dropout_p": DROPOUT_P,
        "confusion_threshold": CONFUSION_THRESHOLD,
        "ae_sweep": ae_sweep,
        "autoencoder": {
            k: v for k, v in selected_ae_summary.items() if k != "history"
        },
        "autoencoder_history": selected_ae_summary["history"],
        "schemes": {
            name: res["summary"] for name, res in all_results.items()
        },
        "histories": {
            name: res["history"] for name, res in all_results.items()
        },
    }
    with open("results_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=4, ensure_ascii=False)
    print("Guardado: results_summary.json")

    # 4. Resumen en consola para el informe
    print("\n================ RESUMEN BARRIDO LATENTE (AE, 12 épocas) ================")
    for k, v in ae_sweep.items():
        print(
            f"  z={v['latent_dim']:>3d} | Params: {v['params_total']:>7,d} | BestEp: {v['best_epoch']:2d} | "
            f"Train MSE@best: {v['train_loss_at_best']:.5f} | Val MSE@best: {v['valid_loss_at_best']:.5f}"
        )

    print("\n================ RESUMEN CLASIFICADORES (alineado a best_epoch) ================")
    print(
        f"{'Esquema Experimental':<30} | {'Ep':>2} | {'TrAcc@b':>7} | {'ValAcc@b':>8} | "
        f"{'ValLoss@b':>9} | {'TestAcc':>7} | {'TestLoss':>8}"
    )
    print("-" * 86)
    for name, res in all_results.items():
        s = res["summary"]
        print(
            f"{name:<30} | {s['best_epoch']:2d} | {s['train_acc_at_best']*100:6.2f}% | "
            f"{s['valid_acc_at_best']*100:7.2f}% | {s['valid_loss_at_best']:9.4f} | "
            f"{s['test_acc']*100:6.2f}% | {s['test_loss']:8.4f}"
        )

    print("\n================ RECALL POR CLASE EN TEST (%) ================")
    print(f"{'Clase':<13s} | {'Esq.1':>6s} | {'Esq.2':>6s} | {'Esq.3':>6s} | {'Esq.4':>6s}")
    print("-" * 49)
    names_order = [n for n, _, _, _ in schemes_cfg]
    for cname in CLASS_NAMES:
        vals = [all_results[n]["summary"]["per_class_recall_pct"][cname] for n in names_order]
        print(f"{cname:<13s} | {vals[0]:5.1f}% | {vals[1]:5.1f}% | {vals[2]:5.1f}% | {vals[3]:5.1f}%")


if __name__ == "__main__":
    main()
