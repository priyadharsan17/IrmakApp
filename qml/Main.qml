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
    title: "Turkish English Exam Practice"
    color: "#0B1020"

    property color panel: "#141B2D"
    property color panelAlt: "#1B2540"
    property color muted: "#9AA8C2"
    property color accent: "#8B7CFF"
    property color good: "#35C991"
    property color bad: "#FF6B7A"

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
            color: "#10172A"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22
                spacing: 22

                RowLayout {
                    spacing: 10
                    Rectangle {
                        width: 38; height: 38; radius: 12
                        color: accent
                        Label { anchors.centerIn: parent; text: "EN"; color: "white"; font.bold: true }
                    }
                    Column {
                        spacing: 2
                        Label { text: "LANGUAGE LAB"; color: "white"; font.bold: true; font.pixelSize: 13 }
                        Label { text: "Exam preparation"; color: muted; font.pixelSize: 11 }
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#26314A" }

                Label { text: "WORKSPACE"; color: "#667694"; font.pixelSize: 10; font.bold: true }

                NavButton {
                    text: "Dashboard"
                    iconText: "\u2302"
                    selected: exam.page === "dashboard"
                    onClicked: exam.backHome()
                }
                NavButton {
                    text: "My notes"
                    iconText: "\u270E"
                    selected: exam.page === "notes"
                    onClicked: exam.openNotes()
                }
                NavButton {
                    text: "My scores"
                    iconText: "\u25A4"
                    selected: exam.page === "scores"
                    onClicked: exam.openScores()
                }

                Item { Layout.fillHeight: true }

                Rectangle {
                    Layout.fillWidth: true
                    radius: 14
                    color: "#1A2440"
                    implicitHeight: 92
                    Column {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 6
                        Label { text: "Study consistently"; color: "white"; font.bold: true }
                        Label {
                            text: "Small daily practice adds up."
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
            color: "#0B1020"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 30
                spacing: 20

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        spacing: 3
                        Label {
                            text: exam.page === "dashboard" ? "Welcome back" :
                                  exam.page === "exam" ? "Examination" :
                                  exam.page === "notes" ? "Your notes" :
                                  exam.page === "scores" ? "Your scores" : "Test results"
                            color: "white"; font.pixelSize: 26; font.bold: true
                        }
                        Label {
                            text: exam.page === "dashboard" ? "Choose a subject and category to begin." :
                                  exam.page === "exam" ? exam.testTitle :
                                  exam.page === "notes" ? "Your saved notes, all in one place." :
                                  exam.page === "scores" ? "Practice scores and exam scores, grouped for browsing." :
                                  "Review your performance and learn from mistakes."
                            color: muted; font.pixelSize: 13
                        }
                    }
                    Item { Layout.fillWidth: true }
                    ToolButton {
                        text: "\u270E"
                        font.pixelSize: 20
                        onClicked: exam.openNotes()
                        background: Rectangle { radius: 12; color: panel; border.color: "#2A3652" }
                        contentItem: Text { text: parent.text; color: "white"; font.family: "Segoe UI Symbol"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    }
                }

                Loader {
                    id: pageLoader
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    sourceComponent: exam.page === "dashboard" ? dashboardPage :
                                    exam.page === "exam" ? examPage :
                                    exam.page === "notes" ? notesPage :
                                    exam.page === "scores" ? scoresPage : resultsPage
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
            color: selected ? "#27264D" : "transparent"
            border.color: selected ? "#514A9B" : "transparent"
        }
        contentItem: RowLayout {
            spacing: 12
            Label { text: iconText; color: selected ? "#B9B1FF" : muted; font.family: "Segoe UI Symbol"; font.pixelSize: 18 }
            Label { text: navRoot.text; color: navRoot.selected ? "white" : "#AAB6CD"; font.pixelSize: 13; font.weight: navRoot.selected ? Font.DemiBold : Font.Normal }
        }
    }

    component PrimaryButton: Button {
        property bool secondary: false
        implicitHeight: 46
        contentItem: Text {
            text: parent.text
            color: "white"
            font.pixelSize: 13
            font.bold: true
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 11
            color: secondary ? "#202B45" : accent
            border.color: secondary ? "#34415F" : accent
        }
    }

    component StatCard: Rectangle {
        property string caption: ""
        property string value: ""
        property color valueColor: "white"
        Layout.fillWidth: true
        Layout.preferredHeight: 100
        radius: 15
        color: panel
        border.color: "#25314B"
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
                Label { text: "Choose a subject"; color: "white"; font.pixelSize: 20; font.bold: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: exam.subjects
                        delegate: Button {
                            required property var modelData
                            text: modelData.name
                            onClicked: exam.selectSubject(modelData.id)
                            background: Rectangle { radius: 10; color: exam.selectedSubject === modelData.id ? "#39356D" : panel; border.color: exam.selectedSubject === modelData.id ? accent : "#2A3652" }
                            contentItem: Text { text: parent.text; color: "white"; padding: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: "Choose a category"; color: "white"; font.pixelSize: 20; font.bold: true }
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
                            background: Rectangle { radius: 12; color: exam.selectedCategory === modelData.id ? "#27264D" : panel; border.color: exam.selectedCategory === modelData.id ? accent : "#2A3652" }
                            contentItem: Text { text: parent.text; color: "white"; padding: 14; horizontalAlignment: Text.AlignLeft; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: "Choose a set"; color: "white"; font.pixelSize: 20; font.bold: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: exam.activities
                        delegate: Button {
                            required property var modelData
                            text: modelData.name + (modelData.available ? "" : " · content pending")
                            enabled: modelData.available
                            onClicked: exam.selectActivity(modelData.id)
                            background: Rectangle { radius: 10; color: exam.selectedActivity === modelData.id ? "#39356D" : panel; border.color: exam.selectedActivity === modelData.id ? accent : "#2A3652" }
                            contentItem: Text { text: parent.text; color: parent.enabled ? "white" : "#77839A"; padding: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Label { text: exam.testTitle + " · " + exam.totalQuestions + " questions"; color: muted; font.pixelSize: 13 }
                RowLayout {
                    Layout.fillWidth: true
                    PrimaryButton { text: "Start practice"; enabled: exam.totalQuestions > 0; onClicked: { exam.setMode("practice"); exam.startTest() } }
                    PrimaryButton { text: "Start exam"; secondary: true; enabled: exam.totalQuestions > 0; onClicked: { exam.setMode("exam"); exam.startTest() } }
                }
                Label {
                    text: "Exam mode: 120 minutes. Each 4 incorrect answers deducts 1 mark; unanswered questions are not penalised."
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
                Label { text: "QUESTION " + exam.currentQuestion.question_number + " OF " + exam.currentQuestion.total; color: "#B8AEFF"; font.pixelSize: 11; font.bold: true }
                Item { Layout.fillWidth: true }
                Rectangle {
                    visible: exam.mode === "exam"
                    radius: 8; color: "#202B45"; height: 30; width: 156
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        spacing: 8
                        Label { text: "TIME LEFT"; color: muted; font.pixelSize: 9; font.bold: true }
                        Item { Layout.fillWidth: true }
                        Label { text: exam.timeRemainingText; color: "white"; font.family: "Consolas"; font.pixelSize: 12; font.bold: true }
                    }
                }
                Rectangle { radius: 8; color: "#202B45"; height: 30; width: 105
                    Label { anchors.centerIn: parent; text: exam.mode === "practice" ? "PRACTICE" : "EXAM"; color: "white"; font.pixelSize: 10; font.bold: true }
                }
            }
            Rectangle {
                Layout.fillWidth: true; height: 5; radius: 3; color: "#202B45"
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
                        radius: 15; color: "#17223A"; border.color: "#2A3B5D"
                        implicitHeight: passageText.implicitHeight + 38
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 18; spacing: 8
                            Label { text: "READING PASSAGE"; color: "#9F9AFF"; font.pixelSize: 10; font.bold: true }
                            Text { id: passageText; text: exam.currentQuestion.passage || ""; color: "#DCE4F5"; font.pixelSize: 14; lineHeight: 1.35; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        radius: 15; color: panel; border.color: "#2A3652"
                        implicitHeight: questionColumn.implicitHeight + 38
                        ColumnLayout {
                            id: questionColumn
                            anchors.fill: parent; anchors.margins: 20; spacing: 17
                            Label { text: exam.currentQuestion.id || ""; color: muted; font.pixelSize: 11 }
                            Label { text: exam.currentQuestion.question || ""; color: "white"; font.pixelSize: 19; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Repeater {
                                model: Object.keys(exam.currentQuestion.options || {})
                                delegate: Button {
                                    required property string modelData
                                    Layout.fillWidth: true
                                    implicitHeight: 48
                                    enabled: !exam.submitted
                                    text: modelData + "    " + (exam.currentQuestion.options ? (exam.currentQuestion.options[modelData] || "") : "")
                                    contentItem: Text { text: parent.text; color: "white"; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 14; wrapMode: Text.WordWrap }
                                    background: Rectangle {
                                        radius: 10
                                        color: exam.currentQuestion.selected_answer === modelData ? "#39356D" : "#1A2540"
                                        border.width: exam.currentQuestion.selected_answer === modelData ? 2 : 1
                                        border.color: exam.currentQuestion.selected_answer === modelData ? accent : "#2C3956"
                                    }
                                    onClicked: exam.chooseAnswer(modelData)
                                }
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                visible: exam.mode === "practice" && exam.currentQuestion.show_result
                                radius: 10
                                color: exam.currentQuestion.is_correct ? "#173A35" : "#3A202C"
                                implicitHeight: feedbackColumn.implicitHeight + 20
                                ColumnLayout {
                                    id: feedbackColumn
                                    anchors.fill: parent; anchors.margins: 12; spacing: 5
                                    Label { text: exam.currentQuestion.is_correct ? "Correct answer" : "Not quite \u2014 correct answer: " + exam.currentQuestion.correct_answer; color: exam.currentQuestion.is_correct ? good : "#FF9AA5"; font.bold: true }
                                    Label { text: exam.currentQuestion.explanation || ""; color: "#D7E1F0"; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: 12 }
                                }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        radius: 15; color: panel; border.color: "#2A3652"
                        implicitHeight: noteColumn.implicitHeight + 28
                        ColumnLayout {
                            id: noteColumn
                            anchors.fill: parent; anchors.margins: 14; spacing: 8
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: "\u270E  My notes"; color: "white"; font.family: "Segoe UI Symbol"; font.bold: true }
                                Item { Layout.fillWidth: true }
                                Label { text: "Auto-saved"; color: good; font.pixelSize: 10 }
                            }
                            TextArea {
                                id: noteEditor
                                Component.onCompleted: window.rootNoteArea = noteEditor
                                Layout.fillWidth: true
                                implicitHeight: 72
                                placeholderText: "Write a reminder or explanation for this question..."
                                text: exam.noteText
                                color: "white"
                                wrapMode: TextArea.Wrap
                                background: Rectangle { radius: 9; color: "#0F182B"; border.color: "#2B3855" }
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
                PrimaryButton { text: "\u2190 Previous"; secondary: true; enabled: exam.canGoPrevious; onClicked: exam.previousQuestion() }
                Item { Layout.fillWidth: true }
                PrimaryButton {
                    text: exam.canGoNext ? "Next question  \u2192" : (exam.mode === "exam" ? "Submit test" : "Finish")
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
                Label { text: "Saved notes"; color: "white"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                PrimaryButton { text: "Refresh"; secondary: true; onClicked: exam.refreshNotes() }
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
                    border.color: modelData.kind === "group" ? "#2C3956" : "#293650"

                    RowLayout {
                        id: groupRow
                        visible: modelData.kind === "group"
                        anchors.fill: parent
                        anchors.leftMargin: 12 + modelData.level * 18
                        anchors.rightMargin: 12
                        spacing: 10
                        Label {
                            text: modelData.expanded ? "\u25BE" : "\u25B8"
                            color: "#B9B1FF"
                            font.family: "Segoe UI Symbol"
                            font.pixelSize: 17
                        }
                        Label {
                            text: modelData.title
                            color: "white"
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
                            Label { text: modelData.title; color: "#B8AEFF"; font.bold: true }
                            Item { Layout.fillWidth: true }
                            Label { text: modelData.updated_at || ""; color: muted; font.pixelSize: 10 }
                        }
                        Label { text: modelData.question || ""; color: "white"; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Label { text: modelData.note || ""; color: "#C5D0E4"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        PrimaryButton { text: "Open question"; secondary: true; onClicked: exam.openNoteQuestion(modelData.question_id) }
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
                    text: "No notes yet. Add notes while practising questions."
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
                Label { text: "Score history"; color: "white"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                PrimaryButton { text: "Refresh"; secondary: true; onClicked: exam.refreshScores() }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 5
                model: exam.scores
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width
                    height: modelData.kind === "group" ? 42 : scoreCard.implicitHeight + 24
                    radius: 10
                    color: modelData.kind === "group" ? panelAlt : panel
                    border.color: modelData.kind === "group" ? "#2C3956" : "#293650"

                    RowLayout {
                        visible: modelData.kind === "group"
                        anchors.fill: parent
                        anchors.leftMargin: 12 + modelData.level * 18
                        anchors.rightMargin: 12
                        spacing: 10
                        Label {
                            text: modelData.expanded ? "\u25BE" : "\u25B8"
                            color: "#B9B1FF"
                            font.family: "Segoe UI Symbol"
                            font.pixelSize: 17
                        }
                        Label { text: modelData.title || ""; color: "white"; font.bold: true; Layout.fillWidth: true }
                        Label { text: String(modelData.count || 0); color: muted; font.pixelSize: 11 }
                    }
                    ColumnLayout {
                        id: scoreCard
                        visible: modelData.kind === "score"
                        anchors.fill: parent
                        anchors.leftMargin: 14 + modelData.level * 18
                        anchors.rightMargin: 14
                        anchors.topMargin: 12
                        anchors.bottomMargin: 12
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.title || ""; color: "#B8AEFF"; font.bold: true }
                            Item { Layout.fillWidth: true }
                            Label { text: modelData.score_text || ""; color: accent; font.bold: true }
                        }
                        Label { text: modelData.summary_text || ""; color: "white"; font.pixelSize: 12 }
                        Label {
                            visible: modelData.mode === "exam"
                            text: "Time used: " + (modelData.duration_text || "00:00:00")
                            color: muted
                            font.pixelSize: 11
                        }
                    }
                    MouseArea {
                        anchors.fill: parent
                        visible: modelData.kind === "group"
                        onClicked: exam.toggleScoreGroup(modelData.key)
                    }
                }
                Label {
                    anchors.centerIn: parent
                    visible: exam.scoreCount === 0
                    text: "No practice or exam scores yet. Completed tests will appear here."
                    color: muted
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
                StatCard { caption: "CORRECT"; value: String(exam.results.correct || 0); valueColor: good }
                StatCard { caption: "INCORRECT"; value: String(exam.results.incorrect || 0); valueColor: bad }
                StatCard { caption: "ACCURACY"; value: String(exam.results.accuracy || 0) + "%" }
                StatCard { caption: "UNANSWERED"; value: String(exam.results.unanswered || 0); valueColor: "#F6C66A" }
                StatCard {
                    visible: !!exam.results.negative_marking
                    caption: "NET SCORE"
                    value: exam.results.score || "0"
                    valueColor: accent
                }
            }
            Label {
                visible: !!exam.results.negative_marking
                text: "Exam scoring: correct - (incorrect / 4). Time used: " + window.formatDuration(exam.results.time_used_seconds)
                color: muted
                font.pixelSize: 11
            }
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Answer review"; color: "white"; font.pixelSize: 18; font.bold: true }
                Item { Layout.fillWidth: true }
                PrimaryButton { text: "Retest incorrect"; secondary: true; onClicked: exam.retestIncorrect() }
                PrimaryButton { text: "Dashboard"; onClicked: exam.backHome() }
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
                    radius: 12; color: panel; border.color: "#293650"
                    ColumnLayout {
                        id: reviewCol
                        anchors.fill: parent; anchors.margins: 12; spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: modelData.id + "  " + modelData.question; color: "white"; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Label { text: modelData.is_correct ? "CORRECT" : "REVIEW"; color: modelData.is_correct ? good : bad; font.bold: true; font.pixelSize: 10 }
                        }
                        Label { text: "Your answer: " + modelData.selected + "     Correct answer: " + modelData.correct; color: "#C4D0E5"; font.pixelSize: 12 }
                        Label { text: modelData.explanation; color: muted; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                }
            }
        }
    }

    Dialog {
    id: modeDialog

    title: "Choose a study mode"
    modal: true

    width: 360
    height: 230

    anchors.centerIn: parent

    standardButtons: Dialog.Cancel

    background: Rectangle {
        color: panel
        radius: 16
        border.color: "#34415F"
    }

    contentItem: ColumnLayout {
        spacing: 12

        Label {
            text: "How would you like to take this test?"
            color: "white"
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        PrimaryButton {
            text: "Practice mode"
            Layout.fillWidth: true
            onClicked: {
                modeDialog.close()
                exam.setMode("practice")
                exam.startTest()
            }
        }

        PrimaryButton {
            text: "Exam mode"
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
