class ChatMessageModel {
  const ChatMessageModel({
    required this.id,
    required this.role,
    required this.content,
    this.providerUsed,
    this.creditsCharged = 0,
    this.isStreaming = false,
  });

  final String id;
  final String role; // 'user' | 'assistant'
  final String content;
  final String? providerUsed;
  final int creditsCharged;
  final bool isStreaming;

  factory ChatMessageModel.fromJson(Map<String, dynamic> json) =>
      ChatMessageModel(
        id: json['id'] as String,
        role: json['role'] as String,
        content: json['content'] as String,
        providerUsed: json['provider_used'] as String?,
        creditsCharged: (json['credits_charged'] as num?)?.toInt() ?? 0,
      );

  ChatMessageModel copyWith({
    String? content,
    String? providerUsed,
    bool? isStreaming,
  }) =>
      ChatMessageModel(
        id: id,
        role: role,
        content: content ?? this.content,
        providerUsed: providerUsed ?? this.providerUsed,
        creditsCharged: creditsCharged,
        isStreaming: isStreaming ?? this.isStreaming,
      );
}

class ChatSessionModel {
  const ChatSessionModel({
    required this.id,
    required this.reportType,
    required this.title,
    required this.language,
    required this.messages,
  });

  final String id;
  final String reportType;
  final String title;
  final String language;
  final List<ChatMessageModel> messages;

  factory ChatSessionModel.fromJson(Map<String, dynamic> json) =>
      ChatSessionModel(
        id: json['id'] as String,
        reportType: json['report_type'] as String,
        title: json['title'] as String,
        language: json['language'] as String,
        messages: ((json['messages'] as List<dynamic>?) ?? [])
            .map((e) => ChatMessageModel.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class CreditPackModel {
  const CreditPackModel({
    required this.packId,
    required this.credits,
    required this.priceInr,
    required this.priceUsd,
  });

  final String packId;
  final int credits;
  final String priceInr;
  final String priceUsd;

  factory CreditPackModel.fromJson(Map<String, dynamic> json) =>
      CreditPackModel(
        packId: json['pack_id'] as String,
        credits: (json['credits'] as num).toInt(),
        priceInr: json['price_inr'] as String,
        priceUsd: json['price_usd'] as String,
      );
}
