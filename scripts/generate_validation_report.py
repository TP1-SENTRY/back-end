from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


BASE_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = BASE_DIR / "artifacts"
DEFAULT_OUTPUT_PNG = ARTIFACTS_DIR / "validation_metrics_report.png"
DEFAULT_OUTPUT_PDF = ARTIFACTS_DIR / "validation_metrics_report.pdf"
DEFAULT_BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000")


@dataclass
class MetricCard:
    title: str
    value: str
    subtitle: str
    accent: tuple[int, int, int]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fetch_summary(base_url: str) -> Dict[str, Any]:
    candidate_paths = [
        "/metrics/summary",
        "/metrics/metrics/summary",
    ]
    last_error: Optional[Exception] = None

    for path in candidate_paths:
        url = base_url.rstrip("/") + path
        try:
            response = requests.get(url, timeout=8)
            if response.status_code == 200:
                return response.json()
            last_error = Exception(f"HTTP {response.status_code} for {url}")
        except Exception as exc:
            last_error = exc

    return {
            "timestamp": None,
            "uptime_seconds": 0,
            "inference": {
                "avg_latency_ms": 0,
                "avg_fps": 0,
                "frames_processed": 0,
                "avg_confidence": 0,
                "max_confidence": 0,
                "min_confidence": 0,
            },
            "detection": {
                "total_detections": 0,
                "precision_percent": 0,
                "recall_percent": 0,
                "f1_score": 0,
                "false_positive_rate": 0,
                "false_negative_rate": 0,
                "persistence_rate_percent": 0,
                "avg_alert_latency_ms": 0,
                "true_positives": 0,
                "false_positives": 0,
                "true_negatives": 0,
                "false_negatives": 0,
                "avg_confidence_score": 0,
            },
            "_error": str(last_error) if last_error else "Unable to reach metrics endpoint",
        }


def _build_cards(summary: Dict[str, Any]) -> List[MetricCard]:
    inference = summary.get("inference", {}) or {}
    detection = summary.get("detection", {}) or {}

    precision = float(detection.get("precision_percent", 0) or 0)
    false_positive_rate = float(detection.get("false_positive_rate", 0) or 0)
    false_negative_rate = float(detection.get("false_negative_rate", 0) or 0)
    response_time = float(inference.get("avg_latency_ms", 0) or 0)
    alert_latency = float(detection.get("avg_alert_latency_ms", 0) or 0)

    return [
        MetricCard(
            title="Precision",
            value=f"{precision:.2f}%",
            subtitle="Detecciones correctas sobre el total de positivos",
            accent=(46, 204, 113),
        ),
        MetricCard(
            title="Tasa de falsos positivos",
            value=f"{false_positive_rate:.2f}%",
            subtitle="Alertas incorrectas generadas por error",
            accent=(231, 76, 60),
        ),
        MetricCard(
            title="Tasa de falsos negativos",
            value=f"{false_negative_rate:.2f}%",
            subtitle="Casos reales que el sistema no detecto",
            accent=(243, 156, 18),
        ),
        MetricCard(
            title="Tiempo de respuesta del sistema",
            value=f"{response_time:.2f} ms",
            subtitle="Latencia media de inferencia por frame",
            accent=(52, 152, 219),
        ),
        MetricCard(
            title="Latencia de alertas",
            value=f"{alert_latency:.2f} ms",
            subtitle="Tiempo desde la deteccion hasta la alerta/persistencia",
            accent=(155, 89, 182),
        ),
    ]


def _draw_round_rect(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int, fill, outline=None, width: int = 1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, fill):
    draw.text(xy, text, font=font, fill=fill)


def _wrap_text(text: str, font, max_width: int, draw: ImageDraw.ImageDraw) -> List[str]:
    words = text.split()
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [text]


def create_png(summary: Dict[str, Any], output_path: Path) -> Path:
    width, height = 1800, 1400
    image = Image.new("RGB", (width, height), (11, 15, 25))
    draw = ImageDraw.Draw(image)

    title_font = _load_font(54, bold=True)
    subtitle_font = _load_font(24)
    section_font = _load_font(30, bold=True)
    card_title_font = _load_font(28, bold=True)
    card_value_font = _load_font(34, bold=True)
    card_subtitle_font = _load_font(20)
    small_font = _load_font(18)

    # Background gradient
    top_color = (12, 18, 34)
    bottom_color = (21, 28, 48)
    for y in range(height):
        ratio = y / max(height - 1, 1)
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        draw.line((0, y, width, y), fill=(r, g, b))

    # Decorative orbs
    for cx, cy, rad, color in [
        (150, 120, 120, (57, 197, 187)),
        (1640, 110, 150, (155, 89, 182)),
        (1560, 1180, 180, (46, 204, 113)),
    ]:
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=color + (28,))

    # Header panel
    _draw_round_rect(draw, (60, 50, width - 60, 240), 32, fill=(18, 24, 42), outline=(42, 58, 90), width=2)
    _draw_text(draw, (100, 88), "Validacion de Metricas Evaluadas", title_font, (245, 248, 255))
    _draw_text(draw, (100, 160), "Precision, falsos positivos, falsos negativos, tiempo de respuesta y latencia de alertas.", subtitle_font, (190, 201, 222))

    status = "Sin datos"
    if summary.get("detection", {}).get("total_detections", 0) or summary.get("inference", {}).get("frames_processed", 0):
        status = "Datos activos del backend"
    if summary.get("_error"):
        status = f"Fallback local: {summary['_error']}"
    _draw_round_rect(draw, (1320, 80, width - 100, 190), 22, fill=(25, 36, 64), outline=(72, 94, 135), width=2)
    _draw_text(draw, (1350, 105), "Estado de fuente", small_font, (165, 180, 205))
    _draw_text(draw, (1350, 135), status, _load_font(24, bold=True), (255, 255, 255))
    _draw_text(draw, (1350, 165), f"Endpoint: {DEFAULT_BACKEND_URL.rstrip('/')}/metrics/summary", small_font, (165, 180, 205))

    # Metric cards grid
    cards = _build_cards(summary)
    card_positions = [
        (60, 300, 580, 540),
        (610, 300, 1130, 540),
        (1160, 300, 1740, 540),
        (60, 590, 890, 830),
        (940, 590, 1740, 830),
    ]

    for card, pos in zip(cards, card_positions):
        left, top, right, bottom = pos
        _draw_round_rect(draw, pos, 28, fill=(18, 24, 40), outline=card.accent, width=3)
        _draw_round_rect(draw, (left + 18, top + 18, left + 72, top + 72), 18, fill=card.accent)
        _draw_text(draw, (left + 94, top + 24), card.title, card_title_font, (245, 248, 255))
        _draw_text(draw, (left + 38, top + 110), card.value, card_value_font, card.accent)
        wrapped = _wrap_text(card.subtitle, card_subtitle_font, (right - left) - 70, draw)
        yy = top + 165
        for line in wrapped[:3]:
            _draw_text(draw, (left + 38, yy), line, card_subtitle_font, (195, 204, 223))
            yy += 28

    # Bottom explanation panel
    _draw_round_rect(draw, (60, 880, width - 60, 1320), 32, fill=(16, 21, 36), outline=(47, 62, 91), width=2)
    _draw_text(draw, (100, 915), "Lectura rapida", section_font, (245, 248, 255))

    inference = summary.get("inference", {}) or {}
    detection = summary.get("detection", {}) or {}
    bullets = [
        f"Precision: {float(detection.get('precision_percent', 0) or 0):.2f}% de detecciones correctas.",
        f"Falsos positivos: {float(detection.get('false_positive_rate', 0) or 0):.2f}% de alertas incorrectas.",
        f"Falsos negativos: {float(detection.get('false_negative_rate', 0) or 0):.2f}% de casos reales no detectados.",
        f"Tiempo de respuesta: {float(inference.get('avg_latency_ms', 0) or 0):.2f} ms promedio de inferencia.",
        f"Latencia de alertas: {float(detection.get('avg_alert_latency_ms', 0) or 0):.2f} ms desde deteccion hasta registro/alerta.",
    ]
    yy = 980
    for bullet in bullets:
        _draw_text(draw, (105, yy), "•", _load_font(24, bold=True), (91, 192, 235))
        for line in _wrap_text(bullet, small_font, 1500, draw):
            _draw_text(draw, (140, yy), line, small_font, (205, 214, 232))
            yy += 28
        yy += 10

    footer_lines = [
        f"Timestamp: {summary.get('timestamp') or 'N/A'}",
        f"Frames procesados: {int(inference.get('frames_processed', 0) or 0)} | Detecciones totales: {int(detection.get('total_detections', 0) or 0)}",
    ]
    footer_y = 1260
    for line in footer_lines:
        _draw_text(draw, (100, footer_y), line, small_font, (150, 164, 186))
        footer_y += 28

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="PNG")
    return output_path


def create_pdf_from_png(png_path: Path, pdf_path: Path, summary: Dict[str, Any]) -> Path:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(pdf_path), pagesize=landscape(A4))
    page_w, page_h = landscape(A4)

    # Cover page with the PNG scaled to fit.
    img = Image.open(png_path)
    img_reader = ImageReader(str(png_path))
    margin = 24
    max_w = page_w - 2 * margin
    max_h = page_h - 2 * margin
    scale = min(max_w / img.width, max_h / img.height)
    draw_w = img.width * scale
    draw_h = img.height * scale
    x = (page_w - draw_w) / 2
    y = (page_h - draw_h) / 2
    c.drawImage(img_reader, x, y, width=draw_w, height=draw_h, preserveAspectRatio=True, mask='auto')
    c.showPage()

    # Second page with short textual summary.
    c.setFont("Helvetica-Bold", 20)
    c.drawString(36, page_h - 48, "Resumen de validacion")
    c.setFont("Helvetica", 12)
    c.drawString(36, page_h - 72, f"Fuente: {DEFAULT_BACKEND_URL.rstrip('/')}/metrics/summary")

    inference = summary.get("inference", {}) or {}
    detection = summary.get("detection", {}) or {}
    lines = [
        f"Precision: {float(detection.get('precision_percent', 0) or 0):.2f}%",
        f"Tasa de falsos positivos: {float(detection.get('false_positive_rate', 0) or 0):.2f}%",
        f"Tasa de falsos negativos: {float(detection.get('false_negative_rate', 0) or 0):.2f}%",
        f"Tiempo de respuesta del sistema: {float(inference.get('avg_latency_ms', 0) or 0):.2f} ms",
        f"Latencia de alertas: {float(detection.get('avg_alert_latency_ms', 0) or 0):.2f} ms",
    ]
    y = page_h - 120
    for line in lines:
        c.drawString(48, y, line)
        y -= 22

    c.drawString(48, y - 10, f"Timestamp: {summary.get('timestamp') or 'N/A'}")
    c.drawString(48, y - 32, f"Frames procesados: {int(inference.get('frames_processed', 0) or 0)}")
    c.drawString(48, y - 54, f"Detecciones totales: {int(detection.get('total_detections', 0) or 0)}")
    c.drawString(48, y - 76, f"Persistencia: {float(detection.get('persistence_rate_percent', 0) or 0):.2f}%")
    c.showPage()
    c.save()
    return pdf_path


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Generate validation metrics report in PNG and PDF.")
    parser.add_argument("--backend-url", default=DEFAULT_BACKEND_URL, help="Backend base URL, e.g. https://... or http://127.0.0.1:8000")
    parser.add_argument("--png", default=str(DEFAULT_OUTPUT_PNG), help="Output PNG path")
    parser.add_argument("--pdf", default=str(DEFAULT_OUTPUT_PDF), help="Output PDF path")
    args = parser.parse_args()

    summary = _fetch_summary(args.backend_url)
    png_path = create_png(summary, Path(args.png))
    pdf_path = create_pdf_from_png(png_path, Path(args.pdf), summary)

    print(json.dumps({
        "png": str(png_path),
        "pdf": str(pdf_path),
        "backend_url": args.backend_url,
        "fallback": bool(summary.get("_error")),
    }, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
