import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: window
    width: 1180
    height: 780
    minimumWidth: 900
    minimumHeight: 640
    visible: true
    title: "Türkçe İngilizce Sınavı"
    color: "#F6F5F1"

    property color panel: "#FFFFFF"
    property color panelAlt: "#EEEDE8"
    property color muted: "#696B66"
    property color accent: "#536B73"
    property color good: "#36745A"
    property color bad: "#A34848"

    function go(pageName) {
        if (pageName === "dashboard") exam.backHome()
        else if (pageName === "notes") exam.openNotes()
    }

    function formatDuration(totalSeconds) {
        const safeSeconds = Math.max(0, Number(totalSeconds) || 0)
        const hours = Math.floor(safeSeconds / 3600)
        const minutes = Math.floor((safeSeconds % 3600) / 60)
        const seconds = Math.floor(safeSeconds % 60)
        return (hours < 10 ? "0" : "") + hours + ":" +
               (minutes < 10 ? "0" : "") + minutes + ":" +
               (seconds < 10 ? "0" : "") + seconds
    }

    function jumpToQuestion(questionNumber) {
        if (noteSaveTimer.running) {
            noteSaveTimer.stop()
            if (rootNoteArea) exam.saveNote(rootNoteArea.text)
        }
        exam.goToQuestion(questionNumber)
    }

    Connections {
        target: exam
        function onPageChanged() { }
        function onChanged() { }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: 238
            Layout.fillHeight: true
            color: "#EEEDE8"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22
                spacing: 22

                RowLayout {
                    spacing: 10
                    Rectangle {
                        width: 38; height: 38; radius: 12
                        color: accent
                        Label { anchors.centerIn: parent; text: "TR"; color: "#FFFFFF"; font.bold: true }
                    }
                    Column {
                        spacing: 2
                        Label { text: "DİL ATÖLYESİ"; color: "#242522"; font.bold: true; font.pixelSize: 13 }
                        Label { text: "Sınav hazırlığı"; color: muted; font.pixelSize: 11 }
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#D8D7D0" }

                Label { text: "ÇALIŞMA ALANI"; color: "#73756F"; font.pixelSize: 10; font.bold: true }

                NavButton {
                    text: "Ana Sayfa"
                    iconText: "\u2302"
                    selected: exam.page === "dashboard"
                    onClicked: exam.backHome()
                }
                NavButton {
                    text: "Notlarım"
                    iconText: "\u270E"
                    selected: exam.page === "notes"
                    onClicked: exam.openNotes()
                }
                NavButton {
                    text: "Puanlarım"
                    iconText: "\u25A4"
                    selected: exam.page === "scores"
                    onClicked: exam.openScores("all")
                }
                NavButton {
                    text: "İstatistikler"
                    iconText: "\u25CE"
                    selected: exam.page === "stats"
                    onClicked: exam.openStats()
                }

                Item { Layout.fillHeight: true }

                Rectangle {
                    Layout.fillWidth: true
                    radius: 14
                    color: "#F0EFEA"
                    implicitHeight: 92
                    Column {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 6
                        Label { text: "Düzenli çalışın"; color: "#242522"; font.bold: true }
                        Label {
                            text: "Her gün az da olsa çalışmak fark yaratır."
                            color: muted
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#F6F5F1"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 30
                spacing: 20

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        spacing: 3
                        Label {
                            text: exam.page === "dashboard" ? "Tekrar hoş geldiniz" :
                                  exam.page === "exam" ? "Sınav" :
                                  exam.page === "notes" ? "Notlarınız" :
                                  exam.page === "scores" ? "Puanlarınız" :
                                  exam.page === "stats" ? "İstatistikler" : "Test sonuçları"
                            color: "#242522"; font.pixelSize: 26; font.bold: true
                        }
                        Label {
                            text: exam.page === "dashboard" ? "Başlamak için ders ve kategori seçin." :
                                  exam.page === "exam" ? exam.testTitle :
                                  exam.page === "notes" ? "Kaydettiğiniz notlar burada." :
                                  exam.page === "scores" ? "Alıştırma ve sınav denemelerinizi filtreleyin." :
                                  exam.page === "stats" ? "Ders alanlarına göre gelişiminizi görün." :
                                  "Sonuçlarınızı inceleyin ve hatalarınızdan öğrenin."
                            color: muted; font.pixelSize: 13
                        }
                    }
                    Item { Layout.fillWidth: true }
                    ToolButton {
                        text: "\u270E"
                        font.pixelSize: 20
                        onClicked: exam.openNotes()
                        background: Rectangle { radius: 12; color: panel; border.color: "#D9D8D1" }
                        contentItem: Text { text: parent.text; color: "#242522"; font.family: "Segoe UI Symbol"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    }
                }

                Loader {
                    id: pageLoader
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    sourceComponent: exam.page === "dashboard" ? dashboardPage :
                                    exam.page === "exam" ? examPage :
                                    exam.page === "notes" ? notesPage :
                                    exam.page === "scores" ? scoresPage :
                                    exam.page === "stats" ? statsPage : resultsPage
                }
            }
        }
    }

    component NavButton: Button {
        id: navRoot
        property string iconText: ""
        property bool selected: false
        Layout.fillWidth: true
        implicitHeight: 46
        background: Rectangle {
            radius: 11
            color: selected ? "#E2E9E8" : "transparent"
            border.color: selected ? "#B5C4C4" : "transparent"
        }
        contentItem: RowLayout {
            spacing: 12
            Label { text: iconText; color: selected ? "#526B73" : muted; font.family: "Segoe UI Symbol"; font.pixelSize: 18 }
            Label { text: navRoot.text; color: navRoot.selected ? "#242522" : "#5B5D58"; font.pixelSize: 13; font.weight: navRoot.selected ? Font.DemiBold : Font.Normal }
        }
    }

    component PrimaryButton: Button {
        property bool secondary: false
        implicitHeight: 46
        contentItem: Text {
            text: parent.text
            color: secondary ? "#242522" : "#FFFFFF"
            font.pixelSize: 13
            font.bold: true
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 11
            color: secondary ? "#EEEDE8" : accent
            border.color: secondary ? "#D0CFC8" : accent
        }
    }

    component StatCard: Rectangle {
        property string caption: ""
        property string value: ""
        property color valueColor: "#242522"
        Layout.fillWidth: true
        Layout.preferredHeight: 100
        radius: 15
        color: panel
        border.color: "#D9D8D1"
        Column {
            anchors.fill: parent
            anchors.margins: 17
            spacing: 8
            Label { text: caption; color: muted; font.pixelSize: 12 }
            Label { text: value; color: valueColor; font.pixelSize: 25; font.bold: true }
        }
    }

    Component {
        id: dashboardPage
        Flickable {
            contentHeight: dashContent.implicitHeight
            clip: true
            ColumnLayout {
                id: dashContent
                width: parent.width
                spacing: 18
                Label { text: "Puan özeti"; color: "#242522"; font.pixelSize: 20; font.bold: true }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 118
                        radius: 13; color: panel; border.color: "#D9D8D1"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14; spacing: 5
                            Label { text: "ALIŞTIRMA"; color: "#526B73"; font.pixelSize: 10; font.bold: true }
                            Label { text: exam.scoreSummary.practice.latest_score; color: "#242522"; font.pixelSize: 19; font.bold: true }
                            Label { text: "En iyi: " + exam.scoreSummary.practice.best_score; color: muted; font.pixelSize: 11 }
                            Label { text: "Deneme: " + exam.scoreSummary.practice.attempts; color: muted; font.pixelSize: 10 }
                        }
                        MouseArea { anchors.fill: parent; onClicked: exam.openScores("practice") }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 118
                        radius: 13; color: panel; border.color: "#D9D8D1"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14; spacing: 5
                            Label { text: "SINAV"; color: "#526B73"; font.pixelSize: 10; font.bold: true }
                            Label { text: exam.scoreSummary.exam.latest_score; color: "#242522"; font.pixelSize: 19; font.bold: true }
                            Label { text: "En iyi: " + exam.scoreSummary.exam.best_score; color: muted; font.pixelSize: 11 }
                            Label { text: "Deneme: " + exam.scoreSummary.exam.attempts; color: muted; font.pixelSize: 10 }
                        }
                        MouseArea { anchors.fill: parent; onClicked: exam.openScores("exam") }
                    }
                }
                Label { text: "Ders seçin"; color: "#242522"; font.pixelSize: 20; font.bold: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: exam.subjects
                        delegate: Button {
                            required property var modelData
                            text: modelData.name
                            onClicked: exam.selectSubject(modelData.id)
                            background: Rectangle { radius: 10; color: exam.selectedSubject === modelData.id ? "#DDE6E5" : panel; border.color: exam.selectedSubject === modelData.id ? accent : "#D9D8D1" }
                            contentItem: Text { text: parent.text; color: "#242522"; padding: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: "Kategori seçin"; color: "#242522"; font.pixelSize: 20; font.bold: true }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 3
                    columnSpacing: 12
                    rowSpacing: 12
                    Repeater {
                        model: exam.categories
                        delegate: Button {
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: 76
                            text: modelData.name
                            onClicked: exam.selectCategory(modelData.id)
                            background: Rectangle { radius: 12; color: exam.selectedCategory === modelData.id ? "#E2E9E8" : panel; border.color: exam.selectedCategory === modelData.id ? accent : "#D9D8D1" }
                            contentItem: Text { text: parent.text; color: "#242522"; padding: 14; horizontalAlignment: Text.AlignLeft; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: "Test seçin"; color: "#242522"; font.pixelSize: 20; font.bold: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: exam.activities
                        delegate: Button {
                            required property var modelData
                            text: modelData.name + (modelData.available ? "" : " · içerik bekleniyor")
                            enabled: modelData.available
                            onClicked: exam.selectActivity(modelData.id)
                            background: Rectangle { radius: 10; color: exam.selectedActivity === modelData.id ? "#DDE6E5" : panel; border.color: exam.selectedActivity === modelData.id ? accent : "#D9D8D1" }
                            contentItem: Text { text: parent.text; color: parent.enabled ? "#242522" : "#92938D"; padding: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: exam.testTitle + " · " + exam.totalQuestions + " soru"; color: muted; font.pixelSize: 13 }
                RowLayout {
                    Layout.fillWidth: true
                    PrimaryButton { text: "Alıştırmayı başlat"; enabled: exam.totalQuestions > 0; onClicked: { exam.setMode("practice"); exam.startTest() } }
                    PrimaryButton { text: "Sınavı başlat"; secondary: true; enabled: exam.totalQuestions > 0; onClicked: { exam.setMode("exam"); exam.startTest() } }
                }
                Label {
                    text: "Sınav süresi: 120 dakika. Her 4 yanlış 1 puan götürür; boş cevaplar puan düşürmez."
                    color: muted
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }
    Component {
        id: examPage
        ColumnLayout {
            spacing: 15
            RowLayout {
                Layout.fillWidth: true
                Label { text: "SORU"; color: "#526B73"; font.pixelSize: 11; font.bold: true }
                TextField {
                    id: questionJump
                    Layout.preferredWidth: 54
                    Layout.preferredHeight: 32
                    text: String(exam.currentQuestion.question_number || 1)
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    selectByMouse: true
                    maximumLength: 3
                    inputMethodHints: Qt.ImhDigitsOnly
                    validator: IntValidator { bottom: 1; top: Math.max(1, exam.currentQuestion.total || 1) }
                    color: "#242522"
                    selectionColor: accent
                    selectedTextColor: "#FFFFFF"
                    background: Rectangle { radius: 7; color: panel; border.color: questionJump.activeFocus ? accent : "#D0CFC8" }
                    onEditingFinished: {
                        window.jumpToQuestion(Number(text))
                        text = String(exam.currentQuestion.question_number || 1)
                    }
                    Connections {
                        target: exam
                        function onChanged() {
                            if (!questionJump.activeFocus)
                                questionJump.text = String(exam.currentQuestion.question_number || 1)
                        }
                    }
                }
                Label { text: "/ " + exam.currentQuestion.total; color: muted; font.pixelSize: 11 }
                Item { Layout.fillWidth: true }
                Rectangle {
                    visible: exam.mode === "exam"
                    radius: 8; color: "#E8E7E1"; height: 30; width: 156
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        spacing: 8
                        Label { text: "KALAN SÜRE"; color: muted; font.pixelSize: 9; font.bold: true }
                        Item { Layout.fillWidth: true }
                        Label { text: exam.timeRemainingText; color: "#242522"; font.family: "Consolas"; font.pixelSize: 12; font.bold: true }
                    }
                }
                Rectangle { radius: 8; color: "#E8E7E1"; height: 30; width: 105
                    Label { anchors.centerIn: parent; text: exam.mode === "practice" ? "ALIŞTIRMA" : "SINAV"; color: "#242522"; font.pixelSize: 10; font.bold: true }
                }
            }
            Rectangle {
                Layout.fillWidth: true; height: 5; radius: 3; color: "#E8E7E1"
                Rectangle { width: parent.width * (exam.currentQuestion.question_number / Math.max(1, exam.currentQuestion.total)); height: parent.height; radius: 3; color: accent }
            }
            ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                ColumnLayout {
                    width: parent.width
                    spacing: 16

                    Rectangle {
                        Layout.fillWidth: true
                        visible: !!exam.currentQuestion.passage
                        radius: 15; color: "#F0EFEA"; border.color: "#D9D8D1"
                        implicitHeight: passageText.implicitHeight + 38
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 18; spacing: 8
                            Label { text: "OKUMA PARÇASI"; color: "#526B73"; font.pixelSize: 10; font.bold: true }
                            Text { id: passageText; text: exam.currentQuestion.passage || ""; color: "#242522"; font.pixelSize: 14; lineHeight: 1.35; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        radius: 15; color: panel; border.color: "#D9D8D1"
                        implicitHeight: questionColumn.implicitHeight + 38
                        ColumnLayout {
                            id: questionColumn
                            anchors.fill: parent; anchors.margins: 20; spacing: 17
                            Label { text: exam.currentQuestion.id || ""; color: muted; font.pixelSize: 11 }
                            Label { text: exam.currentQuestion.question || ""; color: "#242522"; font.pixelSize: 19; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Repeater {
                                model: Object.keys(exam.currentQuestion.options || {})
                                delegate: Button {
                                    required property string modelData
                                    Layout.fillWidth: true
                                    implicitHeight: 48
                                    enabled: !exam.submitted
                                    text: modelData + "    " + (exam.currentQuestion.options ? (exam.currentQuestion.options[modelData] || "") : "")
                                    contentItem: Text { text: parent.text; color: "#242522"; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 14; wrapMode: Text.WordWrap }
                                    background: Rectangle {
                                        radius: 10
                                        color: exam.currentQuestion.selected_answer === modelData ? "#DDE6E5" : "#F6F5F1"
                                        border.width: exam.currentQuestion.selected_answer === modelData ? 2 : 1
                                        border.color: exam.currentQuestion.selected_answer === modelData ? accent : "#D9D8D1"
                                    }
                                    onClicked: exam.chooseAnswer(modelData)
                                }
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                visible: exam.mode === "practice" && exam.currentQuestion.show_result
                                radius: 10
                                color: exam.currentQuestion.is_correct ? "#E8F2EC" : "#F5E8E5"
                                implicitHeight: feedbackColumn.implicitHeight + 20
                                ColumnLayout {
                                    id: feedbackColumn
                                    anchors.fill: parent; anchors.margins: 12; spacing: 5
                                    Label { text: exam.currentQuestion.is_correct ? "Doğru cevap" : "Yanlış — doğru cevap: " + exam.currentQuestion.correct_answer; color: exam.currentQuestion.is_correct ? good : "#A34848"; font.bold: true }
                                    Label { text: exam.currentQuestion.explanation || ""; color: "#50534E"; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: 12 }
                                }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        radius: 15; color: panel; border.color: "#D9D8D1"
                        implicitHeight: noteColumn.implicitHeight + 28
                        ColumnLayout {
                            id: noteColumn
                            anchors.fill: parent; anchors.margins: 14; spacing: 8
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: "\u270E  Notlarım"; color: "#242522"; font.family: "Segoe UI Symbol"; font.bold: true }
                                Item { Layout.fillWidth: true }
                                Label { text: "Otomatik kaydedildi"; color: good; font.pixelSize: 10 }
                            }
                            TextArea {
                                id: noteEditor
                                Component.onCompleted: window.rootNoteArea = noteEditor
                                Layout.fillWidth: true
                                implicitHeight: 72
                                placeholderText: "Bu soru için not veya açıklama yazın..."
                                text: exam.noteText
                                color: "#242522"
                                wrapMode: TextArea.Wrap
                                background: Rectangle { radius: 9; color: "#F7F6F2"; border.color: "#D0CFC8" }
                                onTextChanged: if (activeFocus) noteSaveTimer.restart()
                            }
                            Connections {
                                target: exam
                                function onNoteChanged() {
                                    if (!noteEditor.activeFocus)
                                        noteEditor.text = exam.noteText
                                }
                            }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                PrimaryButton { text: "\u2190 Önceki"; secondary: true; enabled: exam.canGoPrevious; onClicked: exam.previousQuestion() }
                Item { Layout.fillWidth: true }
                PrimaryButton {
                    text: exam.canGoNext ? "Sonraki soru  \u2192" : (exam.mode === "exam" ? "Sınavı bitir" : "Bitir")
                    onClicked: {
                        if (exam.canGoNext) exam.nextQuestion()
                        else exam.submitTest()
                    }
                }
            }
        }
    }

    Timer {
        id: noteSaveTimer
        interval: 350
        repeat: false
        onTriggered: {
            let area = pageLoader.item ? pageLoader.item : null
            // The TextArea writes through the active note field via the saved value below.
            if (rootNoteArea) exam.saveNote(rootNoteArea.text)
        }
    }
    property var rootNoteArea: null

    Component {
        id: notesPage
        ColumnLayout {
            spacing: 14
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Kaydedilen notlar"; color: "#242522"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                PrimaryButton { text: "Yenile"; secondary: true; onClicked: exam.refreshNotes() }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 5
                model: exam.notes
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width
                    height: modelData.kind === "group" ? 42 : noteCard.implicitHeight + 24
                    radius: 10
                    color: modelData.kind === "group" ? panelAlt : panel
                    border.color: modelData.kind === "group" ? "#D9D8D1" : "#D9D8D1"

                    RowLayout {
                        id: groupRow
                        visible: modelData.kind === "group"
                        anchors.fill: parent
                        anchors.leftMargin: 12 + modelData.level * 18
                        anchors.rightMargin: 12
                        spacing: 10
                        Label {
                            text: modelData.expanded ? "\u25BE" : "\u25B8"
                            color: "#526B73"
                            font.family: "Segoe UI Symbol"
                            font.pixelSize: 17
                        }
                        Label {
                            text: modelData.title
                            color: "#242522"
                            font.bold: true
                            Layout.fillWidth: true
                        }
                        Label {
                            text: String(modelData.count)
                            color: muted
                            font.pixelSize: 11
                        }
                    }

                    ColumnLayout {
                        id: noteCard
                        visible: modelData.kind === "note"
                        anchors.fill: parent
                        anchors.leftMargin: 14 + modelData.level * 18
                        anchors.rightMargin: 14
                        anchors.topMargin: 12
                        anchors.bottomMargin: 12
                        spacing: 8
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.title; color: "#526B73"; font.bold: true }
                            Item { Layout.fillWidth: true }
                            Label { text: modelData.updated_at || ""; color: muted; font.pixelSize: 10 }
                        }
                        Label { text: modelData.question || ""; color: "#242522"; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Label { text: modelData.note || ""; color: "#53554F"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        PrimaryButton { text: "Soruyu aç"; secondary: true; onClicked: exam.openNoteQuestion(modelData.question_id) }
                    }
                    MouseArea {
                        anchors.fill: parent
                        visible: modelData.kind === "group"
                        onClicked: exam.toggleNoteGroup(modelData.key)
                    }
                }
                Label {
                    anchors.centerIn: parent
                    visible: exam.notes.length === 0
                    text: "Henüz not yok. Alıştırma sırasında not ekleyebilirsiniz."
                    color: muted
                }
            }
        }
    }

    Component {
        id: scoresPage
        ColumnLayout {
            spacing: 14
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Puan geçmişi"; color: "#242522"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                Button {
                    text: "Tümü"
                    onClicked: exam.setScoreFilter("all")
                    background: Rectangle { radius: 9; color: exam.scoreFilter === "all" ? accent : panelAlt; border.color: "#D0CFC8" }
                    contentItem: Text { text: parent.text; color: exam.scoreFilter === "all" ? "#FFFFFF" : "#242522"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
                Button {
                    text: "Alıştırma"
                    onClicked: exam.setScoreFilter("practice")
                    background: Rectangle { radius: 9; color: exam.scoreFilter === "practice" ? accent : panelAlt; border.color: "#D0CFC8" }
                    contentItem: Text { text: parent.text; color: exam.scoreFilter === "practice" ? "#FFFFFF" : "#242522"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
                Button {
                    text: "Sınav"
                    onClicked: exam.setScoreFilter("exam")
                    background: Rectangle { radius: 9; color: exam.scoreFilter === "exam" ? accent : panelAlt; border.color: "#D0CFC8" }
                    contentItem: Text { text: parent.text; color: exam.scoreFilter === "exam" ? "#FFFFFF" : "#242522"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 8
                model: exam.scores
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width
                    height: scoreCard.implicitHeight + 24
                    radius: 10
                    color: panel
                    border.color: "#D9D8D1"
                    ColumnLayout {
                        id: scoreCard
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 7
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.test_title || ""; color: "#242522"; font.bold: true; Layout.fillWidth: true }
                            Label { text: modelData.score_text || ""; color: "#526B73"; font.bold: true }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.created_at || ""; color: muted; font.pixelSize: 10 }
                            Item { Layout.fillWidth: true }
                            Label { text: modelData.summary_text || ""; color: "#50534E"; font.pixelSize: 12 }
                        }
                        Label {
                            visible: modelData.mode === "exam"
                            text: "Harcanan süre: " + (modelData.duration_text || "Kaydedilmedi")
                            color: muted
                            font.pixelSize: 11
                        }
                    }
                }
                Label {
                    anchors.centerIn: parent
                    visible: exam.scoreCount === 0
                    text: exam.scoreFilter === "all" ? "Henüz puan yok. Tamamlanan testler burada görünür." :
                          "Henüz " + (exam.scoreFilter === "practice" ? "alıştırma" : "sınav") + " puanı yok."
                    color: muted
                }
            }
        }
    }

    Component {
        id: statsPage
        Flickable {
            clip: true
            contentHeight: statsContent.implicitHeight
            ColumnLayout {
                id: statsContent
                width: parent.width
                spacing: 14

                Label { text: "Ders seçin"; color: "#242522"; font.pixelSize: 17; font.bold: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: exam.statsSubjects
                        delegate: Button {
                            required property var modelData
                            text: modelData.name
                            onClicked: exam.selectStatsSubject(modelData.id)
                            background: Rectangle {
                                radius: 10
                                color: exam.subjectStats.subject_id === modelData.id ? "#DDE6E5" : panel
                                border.color: exam.subjectStats.subject_id === modelData.id ? accent : "#D9D8D1"
                            }
                            contentItem: Text {
                                text: parent.text
                                color: "#242522"
                                padding: 10
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Label { text: "Sonuç türü"; color: muted; font.pixelSize: 12 }
                    Item { Layout.fillWidth: true }
                    Repeater {
                        model: [{id: "all", label: "Tümü"}, {id: "practice", label: "Alıştırma"}, {id: "exam", label: "Sınav"}]
                        delegate: Button {
                            required property var modelData
                            text: modelData.label
                            onClicked: exam.setStatsMode(modelData.id)
                            background: Rectangle {
                                radius: 9
                                color: exam.statsMode === modelData.id ? accent : panelAlt
                                border.color: "#D0CFC8"
                            }
                            contentItem: Text {
                                text: parent.text
                                color: exam.statsMode === modelData.id ? "#FFFFFF" : "#242522"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    StatCard { caption: "DOĞRULUK"; value: String(exam.subjectStats.accuracy || 0) + "%"; valueColor: accent }
                    StatCard { caption: "CEVAPLANAN"; value: String(exam.subjectStats.answered || 0) }
                    StatCard { caption: "TAMAMLANAN TEST"; value: String(exam.subjectStats.attempts || 0) }
                }

                Label { text: "Yetenek haritası"; color: "#242522"; font.pixelSize: 17; font.bold: true }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 360
                    radius: 14
                    color: panel
                    border.color: "#D9D8D1"
                    Item {
                        id: radarPlot
                        anchors.fill: parent
                        anchors.margins: 8
                        Canvas {
                            id: radarCanvas
                            anchors.fill: parent
                            onPaint: {
                                const skills = exam.subjectStats.skills || []
                                if (skills.length < 3) return
                                const ctx = getContext("2d")
                                ctx.clearRect(0, 0, width, height)
                                const cx = width / 2
                                const cy = height / 2
                                const radius = Math.min(width, height) * 0.29
                                const count = skills.length
                                for (let ring = 1; ring <= 4; ring++) {
                                    const ringRadius = radius * ring / 4
                                    ctx.beginPath()
                                    for (let i = 0; i < count; i++) {
                                        const angle = -Math.PI / 2 + i * 2 * Math.PI / count
                                        const x = cx + Math.cos(angle) * ringRadius
                                        const y = cy + Math.sin(angle) * ringRadius
                                        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                                    }
                                    ctx.closePath()
                                    ctx.strokeStyle = "#D9D8D1"
                                    ctx.lineWidth = 1
                                    ctx.stroke()
                                }
                                ctx.beginPath()
                                for (let i = 0; i < count; i++) {
                                    const angle = -Math.PI / 2 + i * 2 * Math.PI / count
                                    ctx.moveTo(cx, cy)
                                    ctx.lineTo(cx + Math.cos(angle) * radius, cy + Math.sin(angle) * radius)
                                }
                                ctx.strokeStyle = "#D9D8D1"
                                ctx.stroke()
                                ctx.beginPath()
                                for (let i = 0; i < count; i++) {
                                    const angle = -Math.PI / 2 + i * 2 * Math.PI / count
                                    const valueRadius = radius * Math.max(0, Math.min(100, skills[i].accuracy || 0)) / 100
                                    const x = cx + Math.cos(angle) * valueRadius
                                    const y = cy + Math.sin(angle) * valueRadius
                                    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                                }
                                ctx.closePath()
                                ctx.fillStyle = "rgba(83, 107, 115, 0.22)"
                                ctx.strokeStyle = "#536B73"
                                ctx.lineWidth = 2
                                ctx.fill()
                                ctx.stroke()
                                for (let i = 0; i < count; i++) {
                                    const angle = -Math.PI / 2 + i * 2 * Math.PI / count
                                    const valueRadius = radius * Math.max(0, Math.min(100, skills[i].accuracy || 0)) / 100
                                    ctx.beginPath()
                                    ctx.arc(cx + Math.cos(angle) * valueRadius, cy + Math.sin(angle) * valueRadius, 3, 0, 2 * Math.PI)
                                    ctx.fillStyle = "#536B73"
                                    ctx.fill()
                                }
                            }
                            Connections {
                                target: exam
                                function onChanged() { radarCanvas.requestPaint() }
                            }
                        }
                        Repeater {
                            model: exam.subjectStats.skills || []
                            delegate: Label {
                                required property var modelData
                                required property int index
                                property real axisAngle: -Math.PI / 2 + index * 2 * Math.PI / Math.max(1, exam.subjectStats.skills.length)
                                width: 90
                                height: 34
                                x: radarPlot.width / 2 + Math.cos(axisAngle) * Math.min(radarPlot.width, radarPlot.height) * 0.40 - width / 2
                                y: radarPlot.height / 2 + Math.sin(axisAngle) * Math.min(radarPlot.width, radarPlot.height) * 0.40 - height / 2
                                text: modelData.name + "\n" + modelData.accuracy + "%"
                                color: "#50534E"
                                font.pixelSize: 9
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                wrapMode: Text.WordWrap
                            }
                        }
                        Label {
                            anchors.centerIn: parent
                            visible: (exam.subjectStats.answered || 0) === 0
                            text: "Tamamlanmış cevap yok\nÖnce bir test çözün."
                            color: muted
                            font.pixelSize: 12
                            horizontalAlignment: Text.AlignHCenter
                        }
                    }
                }

                Label { text: "Alanlara göre doğruluk"; color: "#242522"; font.pixelSize: 17; font.bold: true }
                Repeater {
                    model: exam.subjectStats.skills || []
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 10
                        Label { text: modelData.name; color: "#50534E"; font.pixelSize: 11; Layout.preferredWidth: 142 }
                        Rectangle {
                            Layout.fillWidth: true
                            height: 7
                            radius: 4
                            color: "#E8E7E1"
                            Rectangle {
                                width: parent.width * Math.max(0, Math.min(100, modelData.accuracy || 0)) / 100
                                height: parent.height
                                radius: 4
                                color: accent
                            }
                        }
                        Label { text: modelData.answered > 0 ? modelData.accuracy + "%  ·  " + modelData.answered : "Veri yok"; color: muted; font.pixelSize: 10; Layout.preferredWidth: 82; horizontalAlignment: Text.AlignRight }
                    }
                }
            }
        }
    }

    Component {
        id: resultsPage
        ColumnLayout {
            spacing: 16
            RowLayout {
                Layout.fillWidth: true
                StatCard { caption: "DOĞRU"; value: String(exam.results.correct || 0); valueColor: good }
                StatCard { caption: "YANLIŞ"; value: String(exam.results.incorrect || 0); valueColor: bad }
                StatCard { caption: "DOĞRULUK"; value: String(exam.results.accuracy || 0) + "%" }
                StatCard { caption: "BOŞ"; value: String(exam.results.unanswered || 0); valueColor: "#9A6A1C" }
                StatCard {
                    visible: !!exam.results.negative_marking
                    caption: "NET PUAN"
                    value: exam.results.score || "0"
                    valueColor: accent
                }
            }
            Label {
                visible: !!exam.results.negative_marking
                text: "Puan hesabı: doğru - (yanlış / 4). Harcanan süre: " + window.formatDuration(exam.results.time_used_seconds)
                color: muted
                font.pixelSize: 11
            }
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Cevapların incelenmesi"; color: "#242522"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                PrimaryButton { text: "Yanlışları tekrar çöz"; secondary: true; onClicked: exam.retestIncorrect() }
                PrimaryButton { text: "Ana Sayfa"; onClicked: exam.backHome() }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 8
                model: exam.results.review || []
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width
                    height: reviewCol.implicitHeight + 24
                    radius: 12; color: panel; border.color: "#D9D8D1"
                    ColumnLayout {
                        id: reviewCol
                        anchors.fill: parent; anchors.margins: 12; spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.id + "  " + modelData.question; color: "#242522"; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Label { text: modelData.is_correct ? "DOĞRU" : "İNCELE"; color: modelData.is_correct ? good : bad; font.bold: true; font.pixelSize: 10 }
                        }
                        Label { text: "Cevabınız: " + modelData.selected + "     Doğru cevap: " + modelData.correct; color: "#50534E"; font.pixelSize: 12 }
                        Label { text: modelData.explanation; color: muted; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                }
            }
        }
    }

    Dialog {
    id: modeDialog

    title: "Çalışma modunu seçin"
    modal: true

    width: 360
    height: 230

    anchors.centerIn: parent

    standardButtons: Dialog.Cancel

    background: Rectangle {
        color: panel
        radius: 16
        border.color: "#D0CFC8"
    }

    contentItem: ColumnLayout {
        spacing: 12

        Label {
            text: "Bu testi hangi modda çözmek istersiniz?"
            color: "#242522"
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        PrimaryButton {
            text: "Alıştırma modu"
            Layout.fillWidth: true
            onClicked: {
                modeDialog.close()
                exam.setMode("practice")
                exam.startTest()
            }
        }

        PrimaryButton {
            text: "Sınav modu"
            secondary: true
            Layout.fillWidth: true
            onClicked: {
                modeDialog.close()
                exam.setMode("exam")
                exam.startTest()
            }
        }
    }
}
}

