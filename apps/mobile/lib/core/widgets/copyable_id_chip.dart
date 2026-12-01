import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../theme/app_tokens.dart';

class CopyableIdChip extends StatefulWidget {
  const CopyableIdChip({
    super.key,
    required this.label,
    required this.displayText,
    required this.copyValue,
    required this.copyLabel,
    required this.copiedLabel,
  });

  final String label;
  final String displayText;
  final String copyValue;
  final String copyLabel;
  final String copiedLabel;

  @override
  State<CopyableIdChip> createState() => _CopyableIdChipState();
}

class _CopyableIdChipState extends State<CopyableIdChip> {
  static const Duration _feedbackDuration = Duration(seconds: 2);

  bool _isCopied = false;

  Future<void> _copy() async {
    await Clipboard.setData(ClipboardData(text: widget.copyValue));
    if (!mounted) return;
    setState(() => _isCopied = true);
    await Future<void>.delayed(_feedbackDuration);
    if (mounted) setState(() => _isCopied = false);
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsetsDirectional.only(
        start: AppSpacing.md,
        end: AppSpacing.sm,
        top: AppSpacing.sm,
        bottom: AppSpacing.sm,
      ),
      decoration: BoxDecoration(
        color: AppColors.surfaceLow,
        borderRadius: BorderRadius.circular(AppRadius.card),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(widget.label, style: AppTextStyles.bodySm),
                Text(
                  widget.displayText,
                  textDirection: TextDirection.ltr,
                  style: AppTextStyles.dataMono.copyWith(
                    color: AppColors.onSurface,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
          TextButton.icon(
            onPressed: _copy,
            style: TextButton.styleFrom(
              minimumSize: const Size(0, AppSizes.minTouchTarget),
              foregroundColor: AppColors.secondary,
            ),
            icon: Icon(_isCopied ? Icons.check : Icons.content_copy, size: 18),
            label: Text(
              _isCopied ? widget.copiedLabel : widget.copyLabel,
              style: AppTextStyles.labelMd,
            ),
          ),
        ],
      ),
    );
  }
}