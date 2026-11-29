import 'dart:io';
import 'package:flutter/material.dart';
import '../theme/app_tokens.dart';

/// 16:10 rounded photo with a small "Retake" pill at top-right.
/// Purely presentational — caller owns the callback.
class PhotoPreview extends StatelessWidget {
  const PhotoPreview({
    super.key,
    required this.image,
    required this.onRetake,
  });

  final File image;
  final VoidCallback onRetake;

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: 16 / 10,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppRadii.xl),
        child: Stack(
          fit: StackFit.expand,
          children: [
            Container(
              color: AppColors.surfaceContainerHigh,
              child: Image.file(image, fit: BoxFit.cover),
            ),
            // Retake pill (top-right)
            Positioned(
              top: 8,
              right: 8,
              child: Material(
                color: Colors.black.withValues(alpha: 0.65),
                shape: const StadiumBorder(),
                child: InkWell(
                  customBorder: const StadiumBorder(),
                  onTap: onRetake,
                  child: Padding(
                    padding: const EdgeInsets.symmetric(
                        horizontal: 12, vertical: 8),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: const [
                        Icon(Icons.photo_camera_outlined,
                            size: 16, color: Colors.white),
                        SizedBox(width: 6),
                        Text('Retake',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              letterSpacing: 0.4,
                            )),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}