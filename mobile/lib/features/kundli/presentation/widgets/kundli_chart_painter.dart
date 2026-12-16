import 'package:flutter/material.dart';

import '../../../../core/theme/astro_theme.dart';
import '../../domain/kundli_models.dart';

enum KundliChartStyle { northIndian, southIndian }

const Map<String, String> _planetAbbr = {
  'Sun': 'Su',
  'Moon': 'Mo',
  'Mars': 'Ma',
  'Mercury': 'Me',
  'Jupiter': 'Ju',
  'Venus': 'Ve',
  'Saturn': 'Sa',
  'Rahu': 'Ra',
  'Ketu': 'Ke',
};

/// Interactive North Indian Diamond & South Indian Square Kundli Chart Widget.
class KundliChartWidget extends StatelessWidget {
  const KundliChartWidget({
    super.key,
    required this.chart,
    required this.style,
    required this.planets,
    this.size = 340,
  });

  final ChartData chart;
  final KundliChartStyle style;
  final Map<String, PlanetPosition> planets;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: AstroColors.obsidian,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AstroColors.gold.withValues(alpha: 0.65), width: 1.5),
        boxShadow: [
          BoxShadow(
            color: AstroColors.gold.withValues(alpha: 0.12),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: CustomPaint(
        size: Size(size, size),
        painter: KundliChartPainter(
          chart: chart,
          style: style,
          planets: planets,
        ),
      ),
    );
  }
}

class KundliChartPainter extends CustomPainter {
  KundliChartPainter({
    required this.chart,
    required this.style,
    required this.planets,
  });

  final ChartData chart;
  final KundliChartStyle style;
  final Map<String, PlanetPosition> planets;

  String _formatPlanetLabel(String planetName) {
    final abbr = _planetAbbr[planetName] ?? planetName.substring(0, 2);
    final pos = planets[planetName];
    if (pos == null) return abbr;
    final retro = pos.isRetrograde ? '*' : '';
    final combust = pos.isCombust ? '^' : '';
    return '$abbr$retro$combust';
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (style == KundliChartStyle.northIndian) {
      _paintNorthIndian(canvas, size);
    } else {
      _paintSouthIndian(canvas, size);
    }
  }

  void _paintNorthIndian(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    final linePaint = Paint()
      ..color = AstroColors.gold.withValues(alpha: 0.75)
      ..strokeWidth = 1.3
      ..style = PaintingStyle.stroke;

    // Subtle cosmic inner fill for Lagna diamond
    final lagnaFill = Paint()
      ..color = AstroColors.gold.withValues(alpha: 0.06)
      ..style = PaintingStyle.fill;
    final lagnaPath = Path()
      ..moveTo(w * 0.5, 0)
      ..lineTo(w * 0.75, h * 0.25)
      ..lineTo(w * 0.5, h * 0.5)
      ..lineTo(w * 0.25, h * 0.25)
      ..close();
    canvas.drawPath(lagnaPath, lagnaFill);

    // Outer rectangle, diagonals, and inscribed diamond
    canvas.drawRect(Rect.fromLTWH(0, 0, w, h), linePaint);
    canvas.drawLine(Offset.zero, Offset(w, h), linePaint);
    canvas.drawLine(Offset(w, 0), Offset(0, h), linePaint);

    final diamond = Path()
      ..moveTo(w * 0.5, 0)
      ..lineTo(w, h * 0.5)
      ..lineTo(w * 0.5, h)
      ..lineTo(0, h * 0.5)
      ..close();
    canvas.drawPath(diamond, linePaint);

    // Exact polygon centroids for Houses 1..12 (counter-clockwise from top diamond)
    final houseCenters = <int, Offset>{
      1: Offset(w * 0.50, h * 0.25),
      2: Offset(w * 0.25, h * 0.12),
      3: Offset(w * 0.12, h * 0.25),
      4: Offset(w * 0.25, h * 0.50),
      5: Offset(w * 0.12, h * 0.75),
      6: Offset(w * 0.25, h * 0.88),
      7: Offset(w * 0.50, h * 0.75),
      8: Offset(w * 0.75, h * 0.88),
      9: Offset(w * 0.88, h * 0.75),
      10: Offset(w * 0.75, h * 0.50),
      11: Offset(w * 0.88, h * 0.25),
      12: Offset(w * 0.75, h * 0.12),
    };

    for (final house in chart.houses) {
      final center = houseCenters[house.houseNumber] ?? Offset(w / 2, h / 2);
      final labels = house.planetsInHouse.map(_formatPlanetLabel).toList();
      final planetText = labels.join(' ');

      _drawCenteredText(
        canvas,
        text: '${house.signIndex}',
        center: center.translate(0, labels.isEmpty ? 0 : -11),
        style: const TextStyle(
          color: AstroColors.goldSoft,
          fontSize: 11,
          fontWeight: FontWeight.w700,
        ),
        maxWidth: w * 0.22,
      );

      if (labels.isNotEmpty) {
        _drawCenteredText(
          canvas,
          text: planetText,
          center: center.translate(0, 7),
          style: const TextStyle(
            color: AstroColors.starlight,
            fontSize: 11,
            fontWeight: FontWeight.w600,
            height: 1.2,
          ),
          maxWidth: w * 0.22,
        );
      }
    }
  }

  void _paintSouthIndian(Canvas canvas, Size size) {
    final cellW = size.width / 4;
    final cellH = size.height / 4;

    final linePaint = Paint()
      ..color = AstroColors.gold.withValues(alpha: 0.75)
      ..strokeWidth = 1.2
      ..style = PaintingStyle.stroke;

    // Fixed Rashi coordinates (1=Aries .. 12=Pisces) clockwise around perimeter
    const signGridCoords = <int, (int row, int col)>{
      12: (0, 0),
      1: (0, 1),
      2: (0, 2),
      3: (0, 3),
      4: (1, 3),
      5: (2, 3),
      6: (3, 3),
      7: (3, 2),
      8: (3, 1),
      9: (3, 0),
      10: (2, 0),
      11: (1, 0),
    };

    // Map signIndex -> HousePlacement
    final bySign = <int, HousePlacement>{
      for (final h in chart.houses) h.signIndex: h,
    };

    for (final entry in signGridCoords.entries) {
      final signIdx = entry.key;
      final row = entry.value.$1;
      final col = entry.value.$2;
      final rect = Rect.fromLTWH(col * cellW, row * cellH, cellW, cellH);

      final isAscendant = signIdx == chart.ascendantSignIndex;
      if (isAscendant) {
        canvas.drawRect(
          rect,
          Paint()..color = AstroColors.gold.withValues(alpha: 0.08),
        );
        // Traditional diagonal Lagna corner markers
        canvas.drawLine(
          Offset(rect.left, rect.top + 14),
          Offset(rect.left + 14, rect.top),
          linePaint,
        );
        canvas.drawLine(
          Offset(rect.left, rect.top + 20),
          Offset(rect.left + 20, rect.top),
          linePaint,
        );
      }
      canvas.drawRect(rect, linePaint);

      final house = bySign[signIdx];
      final signName = house?.signName.substring(0, 3) ?? '';
      final planetLabels =
          (house?.planetsInHouse ?? []).map(_formatPlanetLabel).join(' ');

      _drawCenteredText(
        canvas,
        text: isAscendant ? '$signName • Asc' : signName,
        center: Offset(rect.center.dx, rect.top + 14),
        style: TextStyle(
          color: isAscendant ? AstroColors.gold : AstroColors.mutedSlate,
          fontSize: 9.5,
          fontWeight: FontWeight.w700,
        ),
        maxWidth: cellW - 8,
      );

      if (planetLabels.isNotEmpty) {
        _drawCenteredText(
          canvas,
          text: planetLabels,
          center: rect.center.translate(0, 6),
          style: const TextStyle(
            color: AstroColors.starlight,
            fontSize: 11,
            fontWeight: FontWeight.w600,
            height: 1.25,
          ),
          maxWidth: cellW - 8,
        );
      }
    }

    // Center 2x2 informational block
    final centerRect = Rect.fromLTWH(cellW, cellH, cellW * 2, cellH * 2);
    canvas.drawRect(centerRect, linePaint);
    _drawCenteredText(
      canvas,
      text: '${chart.chartType} Chart\nLagna: ${chart.ascendantSignName}',
      center: centerRect.center,
      style: const TextStyle(
        color: AstroColors.goldSoft,
        fontSize: 13,
        fontWeight: FontWeight.w700,
        height: 1.4,
      ),
      maxWidth: cellW * 1.8,
    );
  }

  void _drawCenteredText(
    Canvas canvas, {
    required String text,
    required Offset center,
    required TextStyle style,
    required double maxWidth,
  }) {
    final painter = TextPainter(
      text: TextSpan(text: text, style: style),
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
      maxLines: 4,
    )..layout(maxWidth: maxWidth);

    painter.paint(
      canvas,
      Offset(center.dx - painter.width / 2, center.dy - painter.height / 2),
    );
  }

  @override
  bool shouldRepaint(covariant KundliChartPainter oldDelegate) =>
      oldDelegate.chart != chart ||
      oldDelegate.style != style ||
      oldDelegate.planets != planets;
}
