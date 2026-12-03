import unittest
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[1]


class DockerfileTest(unittest.TestCase):
    def test_every_config_file_is_copied_into_the_image(self):
        dockerfile = (SERVICE / "Dockerfile").read_text(encoding="utf-8")
        for path in (SERVICE / "config").iterdir():
            self.assertIn(path.name, dockerfile, f"{path.name} would be missing from the Docker image")

    def test_every_package_is_copied_into_the_image(self):
        dockerfile = (SERVICE / "Dockerfile").read_text(encoding="utf-8")
        for path in SERVICE.iterdir():
            if path.is_dir() and (path / "__init__.py").exists():
                self.assertIn(f"COPY {path.name}/", dockerfile)


if __name__ == "__main__":
    unittest.main()
