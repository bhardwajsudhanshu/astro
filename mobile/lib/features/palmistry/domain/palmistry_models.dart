import '../../kundli/domain/kundli_models.dart';

class LineReading {
  const LineReading({
    required this.lineName,
    required this.visibility,
    required this.shapeAndLength,
    required this.interpretation,
  });

  final String lineName;
  final String visibility;
  final String shapeAndLength;
  final String interpretation;

  factory LineReading.fromJson(Map<String, dynamic> json) => LineReading(
        lineName: json['line_name'] as String,
        visibility: json['visibility'] as String,
        shapeAndLength: json['shape_and_length'] as String,
        interpretation: json['interpretation'] as String,
      );
}

class MountReading {
  const MountReading({
    required this.mountName,
    required this.prominence,
    required this.specialMarkings,
    required this.interpretation,
  });

  final String mountName;
  final String prominence;
  final String specialMarkings;
  final String interpretation;

  factory MountReading.fromJson(Map<String, dynamic> json) => MountReading(
        mountName: json['mount_name'] as String,
        prominence: json['prominence'] as String,
        specialMarkings: json['special_markings'] as String,
        interpretation: json['interpretation'] as String,
      );
}

class PalmistryAIReading {
  const PalmistryAIReading({
    required this.isValidPalm,
    this.rejectionReason,
    required this.imageQualityScore,
    required this.handElementType,
    required this.majorLines,
    required this.minorLines,
    required this.mounts,
    this.overallSummary,
    required this.guidanceRemedies,
  });

  final bool isValidPalm;
  final String? rejectionReason;
  final double imageQualityScore;
  final String handElementType;
  final List<LineReading> majorLines;
  final List<LineReading> minorLines;
  final List<MountReading> mounts;
  final String? overallSummary;
  final List<RemedyItem> guidanceRemedies;

  factory PalmistryAIReading.fromJson(Map<String, dynamic> json) =>
      PalmistryAIReading(
        isValidPalm: json['is_valid_palm'] as bool,
        rejectionReason: json['rejection_reason'] as String?,
        imageQualityScore: (json['image_quality_score'] as num).toDouble(),
        handElementType: (json['hand_element_type'] as String?) ?? 'Unknown',
        majorLines: ((json['major_lines'] as List<dynamic>?) ?? [])
            .map((e) => LineReading.fromJson(e as Map<String, dynamic>))
            .toList(),
        minorLines: ((json['minor_lines'] as List<dynamic>?) ?? [])
            .map((e) => LineReading.fromJson(e as Map<String, dynamic>))
            .toList(),
        mounts: ((json['mounts'] as List<dynamic>?) ?? [])
            .map((e) => MountReading.fromJson(e as Map<String, dynamic>))
            .toList(),
        overallSummary: json['overall_summary'] as String?,
        guidanceRemedies: ((json['guidance_remedies'] as List<dynamic>?) ?? [])
            .map((e) => RemedyItem.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class PalmistryReportModel {
  const PalmistryReportModel({
    required this.id,
    required this.imageStorageUrl,
    required this.dominantHand,
    required this.imageQualityScore,
    required this.aiReading,
    required this.language,
  });

  final String id;
  final String imageStorageUrl;
  final String dominantHand;
  final double imageQualityScore;
  final PalmistryAIReading aiReading;
  final String language;

  factory PalmistryReportModel.fromJson(Map<String, dynamic> json) =>
      PalmistryReportModel(
        id: json['id'] as String,
        imageStorageUrl: json['image_storage_url'] as String,
        dominantHand: json['dominant_hand'] as String,
        imageQualityScore: (json['image_quality_score'] as num).toDouble(),
        aiReading: PalmistryAIReading.fromJson(
          json['ai_reading_json'] as Map<String, dynamic>,
        ),
        language: json['language'] as String,
      );
}
