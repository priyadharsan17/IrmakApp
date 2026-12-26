import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from backend.exam_manager import ExamManager
from backend.user_data import initialize_user_data


def main():

    QQuickStyle.setStyle("Basic")

    app = QGuiApplication(sys.argv)
    app.setApplicationName("Türkçe İngilizce Sınavı")

    base_dir = Path(__file__).resolve().parent
    version = json.loads((base_dir / "version.json").read_text(encoding="utf-8"))
    app.setApplicationVersion(f"{version['major']}.{version['minor']}.{version['patch']}")
    app_icon = base_dir / "assets" / "irmak-book.ico"
    if app_icon.is_file():
        app.setWindowIcon(QIcon(str(app_icon)))
    user_data_dir = Path(os.environ.get("IRMAKAPP_USER_DATA_DIR", r"C:\IrmakApp\UserData"))
    initialize_user_data(base_dir, user_data_dir)
    manager = ExamManager(base_dir, user_data_dir)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("exam", manager)
    engine.load(QUrl.fromLocalFile(str(base_dir / "qml" / "Main.qml")))

    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

