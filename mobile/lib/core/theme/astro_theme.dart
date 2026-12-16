import 'dart:ui';

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Cosmic obsidian & gold palette for AstroAI.
class AstroColors {
  const AstroColors._();

  static const Color obsidian = Color(0xFF0B0D17);
  static const Color deepIndigo = Color(0xFF131629);
  static const Color cardSurface = Color(0xFF181C34);
  static const Color gold = Color(0xFFD4AF37);
  static const Color goldSoft = Color(0xFFF3D98B);
  static const Color starlight = Color(0xFFF4F6FB);
  static const Color mutedSlate = Color(0xFF9EA5C4);
  static const Color cosmicPurple = Color(0xFF7B61FF);
  static const Color nebulaTeal = Color(0xFF2DD4BF);
  static const Color crimsonAlert = Color(0xFFEF4444);
  static const Color borderGlow = Color(0x33D4AF37);
}

class AstroTheme {
  const AstroTheme._();

  static ThemeData get darkTheme {
    final baseText = GoogleFonts.plusJakartaSansTextTheme(
      ThemeData.dark().textTheme,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: AstroColors.obsidian,
      colorScheme: const ColorScheme.dark(
        primary: AstroColors.gold,
        onPrimary: AstroColors.obsidian,
        secondary: AstroColors.cosmicPurple,
        onSecondary: AstroColors.starlight,
        surface: AstroColors.deepIndigo,
        onSurface: AstroColors.starlight,
        error: AstroColors.crimsonAlert,
      ),
      textTheme: baseText.copyWith(
        displaySmall: GoogleFonts.cinzel(
          color: AstroColors.goldSoft,
          fontWeight: FontWeight.w700,
          fontSize: 24,
        ),
        headlineSmall: GoogleFonts.cinzel(
          color: AstroColors.starlight,
          fontWeight: FontWeight.w600,
          fontSize: 20,
        ),
        titleMedium: baseText.titleMedium?.copyWith(
          color: AstroColors.starlight,
          fontWeight: FontWeight.w600,
        ),
        bodyMedium: baseText.bodyMedium?.copyWith(
          color: AstroColors.starlight,
          height: 1.5,
        ),
        bodySmall: baseText.bodySmall?.copyWith(
          color: AstroColors.mutedSlate,
        ),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: AstroColors.obsidian.withValues(alpha: 0.92),
        foregroundColor: AstroColors.starlight,
        elevation: 0,
        centerTitle: true,
        titleTextStyle: GoogleFonts.cinzel(
          color: AstroColors.goldSoft,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.8,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AstroColors.deepIndigo.withValues(alpha: 0.85),
        labelStyle: const TextStyle(color: AstroColors.mutedSlate),
        hintStyle: TextStyle(color: AstroColors.mutedSlate.withValues(alpha: 0.65)),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AstroColors.borderGlow),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AstroColors.borderGlow),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AstroColors.gold, width: 1.4),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AstroColors.gold,
          foregroundColor: AstroColors.obsidian,
          minimumSize: const Size.fromHeight(52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontWeight: FontWeight.w700,
            fontSize: 15,
            letterSpacing: 0.4,
          ),
        ),
      ),
    );
  }
}

/// Reusable glassmorphic cosmic card with subtle gold rim light.
class CosmicGlassCard extends StatelessWidget {
  const CosmicGlassCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.borderColor = AstroColors.borderGlow,
    this.borderRadius = 18,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color borderColor;
  final double borderRadius;

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(borderRadius),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
        child: Container(
          padding: padding,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(borderRadius),
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                AstroColors.cardSurface.withValues(alpha: 0.78),
                AstroColors.deepIndigo.withValues(alpha: 0.65),
              ],
            ),
            border: Border.all(color: borderColor, width: 1.1),
          ),
          child: child,
        ),
      ),
    );
  }
}
