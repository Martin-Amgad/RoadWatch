import 'dart:io';

import 'package:material_ui/material_ui.dart';

import '../theme/app_tokens.dart';

/// A single detection in the image's natural pixel space: [x1, y1, x2, y2].
class DetectionBox {
  const DetectionBox({
    required this.className,
    required this.confidence,
    required this.bbox,
  });

  final String className;
  final double confidence; // 0..1
  final List<double> bbox; // [x1, y1, x2, y2] in natural pixels

  /// Safely builds from the backend JSON, using detections[0] if present.
  static DetectionBox? fromResponse(Map<String, dynamic> json) {
    final list = json['detections'];
    if (list is! List || list.isEmpty) return null;
    final first = list.first;
    if (first is! Map) return null;
    final bbox = first['bbox'];
    if (bbox is! List || bbox.length < 4) return null;
    return DetectionBox(
      className: (first['class_name'] ?? json['damage_category'] ?? '')
          .toString(),
      confidence: (first['confidence'] as num?)?.toDouble() ?? 0,
      bbox: bbox.take(4).map((e) => (e as num).toDouble()).toList(),
    );
  }
}

class DetectionImage extends StatefulWidget {
  const DetectionImage({
    super.key,
    required this.file,
    required this.detections,
    required this.retakeLabel,
    required this.onRetake,
  });

  final File file;
  final List<DetectionBox> detections;
  final String retakeLabel;
  final VoidCallback onRetake;

  @override
  State<DetectionImage> createState() => _DetectionImageState();
}

class _DetectionImageState extends State<DetectionImage> {
  static const _boxColor = AppColors.tertiaryFixed;
  static const _badgeHeight = 26.0;

  late FileImage _provider;
  ImageStream? _stream;
  ImageStreamListener? _listener;
  Size? _natural;

  @override
  void initState() {
    super.initState();
    _provider = FileImage(widget.file);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _resolve();
  }

  @override
  void didUpdateWidget(covariant DetectionImage old) {
    super.didUpdateWidget(old);
    if (old.file.path != widget.file.path) {
      _provider = FileImage(widget.file);
      _natural = null;
      _resolve();
    }
  }

  void _resolve() {
    _detach();
    final stream = _provider.resolve(createLocalImageConfiguration(context));
    _listener = ImageStreamListener((info, _) {
      if (!mounted) return;
      setState(() {
        _natural = Size(
          info.image.width.toDouble(),
          info.image.height.toDouble(),
        );
      });
    });
    stream.addListener(_listener!);
    _stream = stream;
  }

  void _detach() {
    if (_stream != null && _listener != null) {
      _stream!.removeListener(_listener!);
    }
  }

  @override
  void dispose() {
    _detach();
    super.dispose();
  }

  Rect? _naturalRect(DetectionBox d, Size natural) {
    final b = d.bbox;
    final left = b[0] < b[2] ? b[0] : b[2];
    final right = b[0] < b[2] ? b[2] : b[0];
    final top = b[1] < b[3] ? b[1] : b[3];
    final bottom = b[1] < b[3] ? b[3] : b[1];
    final r = Rect.fromLTRB(
      left.clamp(0.0, natural.width),
      top.clamp(0.0, natural.height),
      right.clamp(0.0, natural.width),
      bottom.clamp(0.0, natural.height),
    );
    return r.isEmpty ? null : r;
  }

  @override
  Widget build(BuildContext context) {
    final natural = _natural;

    return Stack(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(AppRadius.small),
          child: natural == null
              ? const AspectRatio(
                  aspectRatio: 4 / 3,
                  child: Center(child: CircularProgressIndicator()),
                )
              : AspectRatio(
                  aspectRatio: natural.width / natural.height,
                  child: LayoutBuilder(
                    builder: (context, c) {
                      final scale = c.maxWidth / natural.width;

                      final items = <(Rect, DetectionBox)>[];
                      for (final d in widget.detections) {
                        final nr = _naturalRect(d, natural);
                        if (nr == null) continue;
                        items.add((
                          Rect.fromLTRB(
                            nr.left * scale,
                            nr.top * scale,
                            nr.right * scale,
                            nr.bottom * scale,
                          ),
                          d,
                        ));
                      }

                      return Stack(
                        clipBehavior: Clip.none,
                        children: [
                          Positioned.fill(
                            child: Image(image: _provider, fit: BoxFit.fill),
                          ),
                          Positioned.fill(
                            child: CustomPaint(
                              painter: _BoxPainter(
                                items.map((e) => e.$1).toList(),
                                _boxColor,
                              ),
                            ),
                          ),
                        ],
                      );
                    },
                  ),
                ),
        ),
        Positioned(
          right: AppSpacing.sm,
          bottom: AppSpacing.sm,
          child: FilledButton.tonal(
            onPressed: widget.onRetake,
            child: Text(widget.retakeLabel),
          ),
        ),
      ],
    );
  }
}

class _BoxPainter extends CustomPainter {
  _BoxPainter(this.rects, this.color);

  final List<Rect> rects;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final outer = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 5
      ..color = Colors.black.withOpacity(0.7);
    final inner = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3
      ..color = color;

    for (final r in rects) {
      canvas.drawRect(r, outer);
      canvas.drawRect(r, inner);
    }
  }

  @override
  bool shouldRepaint(covariant _BoxPainter old) =>
      old.rects != rects || old.color != color;
}
