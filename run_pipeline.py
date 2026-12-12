import sys

from app.pipeline import DocumentPipeline


def main():

    if len(sys.argv) != 2:

        print(
            "Usage: "
            "python run_pipeline.py <pdf_path>"
        )

        return

    input_file = sys.argv[1]

    pipeline = DocumentPipeline()

    pipeline.process(input_file)


if __name__ == "__main__":
    main()