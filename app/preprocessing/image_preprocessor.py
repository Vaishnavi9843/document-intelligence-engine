from pathlib import Path
import cv2


class ImagePreprocessor:

    def preprocess(
        self,
        image_path: str,
        output_path: str
    ) -> str:

        image = cv2.imread(image_path)

        if image is None:
            raise ValueError(
                f"Could not read image: {image_path}"
            )

        # Convert to grayscale
        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        # Mild denoising
        denoised = cv2.GaussianBlur(
            gray,
            (3, 3),
            0
        )

        # Adaptive thresholding
        processed = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            10
        )

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        cv2.imwrite(
            str(output_path),
            processed
        )

        return str(output_path)