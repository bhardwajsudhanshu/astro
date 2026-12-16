import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';
import '../../payments/presentation/paywall_modal.dart';
import '../domain/chat_models.dart';

class AstroChatScreen extends ConsumerStatefulWidget {
  const AstroChatScreen({super.key, required this.session});

  final ChatSessionModel session;

  @override
  ConsumerState<AstroChatScreen> createState() => _AstroChatScreenState();
}

class _AstroChatScreenState extends ConsumerState<AstroChatScreen> {
  final _inputController = TextEditingController();
  final _scrollController = ScrollController();
  late List<ChatMessageModel> _messages;
  bool _isStreaming = false;

  static const List<String> _suggestedPromptsEn = [
    'When is my strongest career growth window in my current Dasha?',
    'What remedies balance my weak or afflicted planets?',
    'What does my chart indicate for marriage and partnerships?',
  ];

  static const List<String> _suggestedPromptsHi = [
    'मेरी वर्तमान दशा में करियर उन्नति का सबसे शुभ समय कब है?',
    'मेरे कमजोर या पीड़ित ग्रहों के लिए सरल वैदिक उपाय क्या हैं?',
    'मेरी कुंडली और अंकों के अनुसार विवाह व संबंध कैसे रहेंगे?',
  ];

  @override
  void initState() {
    super.initState();
    _messages = List.of(widget.session.messages);
  }

  @override
  void dispose() {
    _inputController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _openPaywall() async {
    await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const CreditPaywallModal(),
    );
  }

  Future<void> _sendMessage([String? preset]) async {
    final text = (preset ?? _inputController.text).trim();
    if (text.isEmpty || _isStreaming) return;

    final user = ref.read(authStateProvider).valueOrNull;
    if ((user?.walletCredits ?? 0) <= 0) {
      await _openPaywall();
      return;
    }

    if (preset == null) _inputController.clear();
    final assistantId = 'stream_${DateTime.now().millisecondsSinceEpoch}';

    setState(() {
      _isStreaming = true;
      _messages.add(
        ChatMessageModel(
          id: 'user_${DateTime.now().millisecondsSinceEpoch}',
          role: 'user',
          content: text,
          creditsCharged: 1,
        ),
      );
      _messages.add(
        ChatMessageModel(
          id: assistantId,
          role: 'assistant',
          content: '',
          isStreaming: true,
        ),
      );
    });
    _scrollToBottom();

    try {
      final stream = ref.read(astroRepositoryProvider).streamChatAnswer(
            sessionId: widget.session.id,
            content: text,
          );

      await for (final evt in stream) {
        if (!mounted) return;
        if (evt.event == 'token') {
          final delta = (evt.data['delta'] as String?) ?? '';
          final provider = evt.data['provider'] as String?;
          setState(() {
            final idx = _messages.indexWhere((m) => m.id == assistantId);
            if (idx != -1) {
              _messages[idx] = _messages[idx].copyWith(
                content: _messages[idx].content + delta,
                providerUsed: provider,
              );
            }
          });
          _scrollToBottom();
        } else if (evt.event == 'done') {
          final remaining = (evt.data['remaining_credits'] as num?)?.toInt();
          if (remaining != null) {
            ref.read(authStateProvider.notifier).updateWalletCredits(remaining);
          }
          setState(() {
            final idx = _messages.indexWhere((m) => m.id == assistantId);
            if (idx != -1) {
              _messages[idx] = _messages[idx].copyWith(isStreaming: false);
            }
          });
        } else if (evt.event == 'error') {
          final remaining = (evt.data['remaining_credits'] as num?)?.toInt();
          if (remaining != null) {
            ref.read(authStateProvider.notifier).updateWalletCredits(remaining);
          }
          throw Exception(evt.data['detail'] ?? 'AI response failed');
        }
      }
    } on InsufficientCreditsException {
      if (mounted) {
        setState(() {
          _messages.removeWhere((m) => m.id == assistantId);
        });
        await _openPaywall();
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          final idx = _messages.indexWhere((m) => m.id == assistantId);
          if (idx != -1) {
            _messages[idx] = _messages[idx].copyWith(
              content: 'Unable to complete response: $e',
              isStreaming: false,
            );
          }
        });
      }
    } finally {
      if (mounted) setState(() => _isStreaming = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authStateProvider).valueOrNull;
    final credits = user?.walletCredits ?? 0;
    final suggestions = widget.session.language == 'hi'
        ? _suggestedPromptsHi
        : _suggestedPromptsEn;

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.session.title),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: ActionChip(
              backgroundColor: AstroColors.cardSurface,
              side: BorderSide(
                color: credits > 0 ? AstroColors.gold : AstroColors.crimsonAlert,
              ),
              avatar: const Icon(Icons.stars, color: AstroColors.gold, size: 16),
              label: Text(
                '$credits Credits',
                style: const TextStyle(color: AstroColors.goldSoft, fontSize: 12),
              ),
              onPressed: _openPaywall,
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: _messages.isEmpty
                ? ListView(
                    padding: const EdgeInsets.all(20),
                    children: [
                      CosmicGlassCard(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Ask Your AI Astrologer',
                              style: Theme.of(context).textTheme.headlineSmall,
                            ),
                            const SizedBox(height: 6),
                            const Text(
                              'Your saved chart context is pre-loaded. Select a question or ask anything below (1 credit per message).',
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),
                      ...suggestions.map(
                        (q) => Padding(
                          padding: const EdgeInsets.only(bottom: 8),
                          child: OutlinedButton(
                            style: OutlinedButton.styleFrom(
                              side: const BorderSide(color: AstroColors.borderGlow),
                              padding: const EdgeInsets.all(14),
                              alignment: Alignment.centerLeft,
                            ),
                            onPressed: () => _sendMessage(q),
                            child: Text(q),
                          ),
                        ),
                      ),
                    ],
                  )
                : ListView.builder(
                    controller: _scrollController,
                    padding: const EdgeInsets.all(16),
                    itemCount: _messages.length,
                    itemBuilder: (context, index) {
                      final msg = _messages[index];
                      final isUser = msg.role == 'user';
                      return Align(
                        alignment:
                            isUser ? Alignment.centerRight : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.only(bottom: 12),
                          constraints: BoxConstraints(
                            maxWidth: MediaQuery.of(context).size.width * 0.82,
                          ),
                          child: CosmicGlassCard(
                            borderColor: isUser
                                ? AstroColors.gold.withValues(alpha: 0.6)
                                : AstroColors.cosmicPurple.withValues(alpha: 0.45),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  msg.content.isEmpty && msg.isStreaming
                                      ? 'Reading planetary alignments...'
                                      : msg.content,
                                ),
                                if (!isUser && msg.providerUsed != null) ...[
                                  const SizedBox(height: 6),
                                  Text(
                                    'via ${msg.providerUsed!.toUpperCase()}',
                                    style: const TextStyle(
                                      fontSize: 10,
                                      color: AstroColors.mutedSlate,
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  ),
          ),
          SafeArea(
            top: false,
            child: Container(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
              color: AstroColors.deepIndigo,
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _inputController,
                      minLines: 1,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        hintText: 'Ask about career, marriage, Dasha, or remedies...',
                      ),
                      onSubmitted: (_) => _sendMessage(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    style: IconButton.styleFrom(
                      backgroundColor: AstroColors.gold,
                      foregroundColor: AstroColors.obsidian,
                    ),
                    onPressed: _isStreaming ? null : () => _sendMessage(),
                    icon: _isStreaming
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: AstroColors.obsidian,
                            ),
                          )
                        : const Icon(Icons.send_rounded),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
