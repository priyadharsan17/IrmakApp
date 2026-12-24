import sys
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from backend.exam_manager import ExamManager


def main():

    QQuickStyle.setStyle("Basic")

    app = QGuiApplication(sys.argv)
    app.setApplicationName("Turkish English Exam Practice")

    base_dir = Path(__file__).resolve().parent
    manager = ExamManager(base_dir)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("exam", manager)
    engine.load(QUrl.fromLocalFile(str(base_dir / "qml" / "Main.qml")))

    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
