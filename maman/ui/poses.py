"""Small variants of the supplied 443px frames, rendered once per process."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient


def blink(frame, knitting):
    result = frame.copy()
    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing)
    eyes = (
        ((196, 147, 10), (256, 150, -7))
        if knitting
        else ((191, 89, -7), (247, 81, -10))
    )
    for x, y, angle in eyes:
        painter.save()
        painter.translate(x, y)
        painter.rotate(angle)
        glow = QRadialGradient(0, 0, 24)
        glow.setColorAt(0, QColor("#ed9e72"))
        glow.setColorAt(0.82, QColor("#c57852"))
        glow.setColorAt(1, QColor("#00c57852"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(-25, -17, 50, 34))
        painter.setPen(QPen(QColor("#47211b"), 3.4, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(QRectF(-18, -10, 36, 17), 195 * 16, 150 * 16)
        painter.restore()
    painter.end()
    return result


def sulk(frame):
    result = frame.copy()
    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
    sweater = QRadialGradient(230, 168, 90)
    sweater.setColorAt(0, QColor("#eea338"))
    sweater.setColorAt(1, QColor("#a25613"))
    painter.fillRect(172, 145, 93, 82, sweater)
    scarf = QPainterPath(QPointF(121, 135))
    scarf.cubicTo(105, -38, 321, -40, 312, 137)
    scarf.cubicTo(284, 170, 240, 194, 217, 216)
    scarf.cubicTo(185, 191, 149, 168, 121, 135)
    cloth = QRadialGradient(233, 58, 136)
    cloth.setColorAt(0, QColor("#e2d78f"))
    cloth.setColorAt(0.68, QColor("#b2a453"))
    cloth.setColorAt(1, QColor("#71612d"))
    painter.setBrush(cloth)
    painter.setPen(QPen(QColor("#645020"), 4))
    painter.drawPath(scarf)
    painter.setClipPath(scarf)
    painter.setPen(Qt.NoPen)
    for y in range(20, 220, 28):
        for x in range(132 + y % 56 // 2, 310, 32):
            painter.setBrush(QColor("#51a94a44"))
            for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3)):
                painter.drawEllipse(QPointF(x + dx, y + dy), 2.6, 2.6)
    painter.end()
    return result
