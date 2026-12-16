import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:purchases_flutter/purchases_flutter.dart';
import 'package:razorpay_flutter/razorpay_flutter.dart';

import '../../../core/theme/astro_theme.dart';
import '../../astro_repository.dart';
import '../../chat/domain/chat_models.dart';

class CreditPaywallModal extends ConsumerStatefulWidget {
  const CreditPaywallModal({super.key});

  @override
  ConsumerState<CreditPaywallModal> createState() => _CreditPaywallModalState();
}

class _CreditPaywallModalState extends ConsumerState<CreditPaywallModal> {
  late final Razorpay _razorpay;
  List<CreditPackModel> _packs = [];
  bool _loading = true;
  bool _processing = false;
  String? _statusMessage;

  @override
  void initState() {
    super.initState();
    _razorpay = Razorpay();
    _razorpay.on(Razorpay.EVENT_PAYMENT_SUCCESS, _onRazorpaySuccess);
    _razorpay.on(Razorpay.EVENT_PAYMENT_ERROR, _onRazorpayError);
    _loadPacks();
  }

  @override
  void dispose() {
    _razorpay.clear();
    super.dispose();
  }

  Future<void> _loadPacks() async {
    try {
      final packs = await ref.read(astroRepositoryProvider).listCreditPacks();
      if (mounted) {
        setState(() {
          _packs = packs;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _statusMessage = 'Failed to load credit packs: $e';
          _loading = false;
        });
      }
    }
  }

  Future<void> _startRazorpayCheckout(CreditPackModel pack) async {
    setState(() {
      _processing = true;
      _statusMessage = null;
    });
    try {
      final order = await ref.read(astroRepositoryProvider).createRazorpayOrder(
            packId: pack.packId,
            currency: 'INR',
          );
      final user = ref.read(authStateProvider).valueOrNull;
      final options = {
        'key': order['razorpay_key_id'],
        'amount': (double.parse(order['amount'].toString()) * 100).round(),
        'order_id': order['gateway_order_id'],
        'name': 'AstroAI',
        'description': '${pack.credits} AI Astrologer Credits',
        'prefill': {
          if (user?.email != null) 'email': user!.email,
          if (user?.phone != null) 'contact': user!.phone,
        },
      };
      _razorpay.open(options);
    } catch (e) {
      if (mounted) {
        setState(() {
          _processing = false;
          _statusMessage = 'Razorpay initialization failed: $e';
        });
      }
    }
  }

  Future<void> _onRazorpaySuccess(PaymentSuccessResponse response) async {
    try {
      final newCredits =
          await ref.read(astroRepositoryProvider).verifyRazorpayPayment(
                orderId: response.orderId ?? '',
                paymentId: response.paymentId ?? '',
                signature: response.signature ?? '',
              );
      ref.read(authStateProvider.notifier).updateWalletCredits(newCredits);
      if (mounted) Navigator.of(context).pop(true);
    } catch (e) {
      if (mounted) {
        setState(() {
          _processing = false;
          _statusMessage = 'Payment verification failed: $e';
        });
      }
    }
  }

  void _onRazorpayError(PaymentFailureResponse response) {
    if (mounted) {
      setState(() {
        _processing = false;
        _statusMessage = 'Payment cancelled or failed (${response.message}).';
      });
    }
  }

  Future<void> _startRevenueCatPurchase(CreditPackModel pack) async {
    setState(() {
      _processing = true;
      _statusMessage = null;
    });
    try {
      final offerings = await Purchases.getOfferings();
      final pkg = offerings.current?.availablePackages.firstWhere(
        (p) => p.storeProduct.identifier.contains('${pack.credits}'),
        orElse: () => offerings.current!.availablePackages.first,
      );
      if (pkg == null) throw Exception('No Store product configured.');
      await Purchases.purchasePackage(pkg);
      final refreshedCredits =
          await ref.read(astroRepositoryProvider).fetchWalletBalance();
      ref.read(authStateProvider.notifier).updateWalletCredits(refreshedCredits);
      if (mounted) Navigator.of(context).pop(true);
    } catch (e) {
      if (mounted) {
        setState(() {
          _processing = false;
          _statusMessage = 'In-App Purchase failed: $e';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
      decoration: const BoxDecoration(
        color: AstroColors.deepIndigo,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        border: Border(top: BorderSide(color: AstroColors.gold, width: 1.5)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 42,
            height: 4,
            decoration: BoxDecoration(
              color: AstroColors.mutedSlate.withValues(alpha: 0.4),
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(height: 14),
          Text(
            'Top Up Cosmic Credits',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 6),
          Text(
            'Each personalized AI Astrologer follow-up question consumes 1 credit.',
            style: Theme.of(context).textTheme.bodySmall,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 16),
          if (_loading)
            const Padding(
              padding: EdgeInsets.all(24),
              child: CircularProgressIndicator(color: AstroColors.gold),
            )
          else
            ..._packs.map(
              (pack) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: CosmicGlassCard(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${pack.credits} Credits',
                              style: const TextStyle(
                                color: AstroColors.goldSoft,
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            Text(
                              '₹${pack.priceInr}  /  \$${pack.priceUsd}',
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
                          ],
                        ),
                      ),
                      TextButton(
                        onPressed: _processing
                            ? null
                            : () => _startRevenueCatPurchase(pack),
                        child: const Text('App Store / Play'),
                      ),
                      const SizedBox(width: 6),
                      ElevatedButton(
                        onPressed: _processing
                            ? null
                            : () => _startRazorpayCheckout(pack),
                        style: ElevatedButton.styleFrom(
                          minimumSize: const Size(100, 40),
                        ),
                        child: const Text('Razorpay'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          if (_statusMessage != null) ...[
            const SizedBox(height: 8),
            Text(
              _statusMessage!,
              style: const TextStyle(color: AstroColors.crimsonAlert, fontSize: 12.5),
            ),
          ],
        ],
      ),
    );
  }
}
