import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: review
    objectName: "quoteReview"
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(920, parent.width - 48)
    height: Math.min(610, parent.height - 48)
    modal: true
    focus: true
    padding: 24
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    property var rows: []
    property int matched: 0
    property bool loading: true
    property string error: ""
    readonly property var entry: list.currentIndex >= 0 && list.currentIndex < rows.length
                                 ? rows[list.currentIndex] : null
    signal locate(int start, int end)
    function present(results, problem) {
        error = problem;
        rows = results;
        loading = false;
        matched = results.filter(r => r.status === "matched").length;
        if (rows.length) {
            list.currentIndex = Math.max(0, results.findIndex(r => r.status !== "matched"));
            list.positionViewAtIndex(list.currentIndex, ListView.Contain);
            list.forceActiveFocus();
        }
    }
    onClosed: {
        rows = [];
        error = "";
        loading = true;
        matched = 0;
    }

    readonly property var labels: ({
        "matched": "Exact match",
        "different": "Check wording",
        "unavailable": "Copy unavailable",
        "incomplete": "Incomplete citation"
    })
    readonly property var guidance: ({
        "matched": "The wording matches the cited lines. Read the context to check your interpretation.",
        "different": "The wording or line range differs. Compare the passages before exporting.",
        "unavailable": "No import matches this filename and hash. To check it, import the same version again.",
        "incomplete": "A quotation or its source details are incomplete. Insert the passage again from Sources."
    })
    background: Rectangle {
        color: "white"
        border.color: "#d8dcd2"
        radius: 22
    }
    Overlay.modal: Rectangle { color: "#59202a32" }

    component ReviewAction: Button {
        id: action
        property bool primary: false
        implicitHeight: 38
        implicitWidth: contentItem.implicitWidth + 32
        contentItem: Text {
            text: action.text
            color: action.primary ? "white" : "#242723"
            font.pixelSize: 13
            font.weight: Font.Medium
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 12
            color: action.primary ? (action.down ? "#184496" : "#245dc9") : (action.down ? "#e3ecfb" : "white")
            border.color: action.activeFocus ? "#122f69" : action.primary ? "#245dc9" : "#d8dcd2"
            border.width: action.activeFocus ? 2 : 1
        }
    }
    component Passage: ScrollView {
        id: viewport
        property alias text: passage.text
        property string label: ""
        property var mark: []
        property color highlight: "#ccebd9"
        function focusPassage() {
            passage.deselect();
            passage.cursorPosition = 0;
            if (mark && mark[1] > mark[0])
                passage.select(mark[1], mark[0]);
        }
        onTextChanged: Qt.callLater(focusPassage)
        onMarkChanged: Qt.callLater(focusPassage)
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredHeight: 120
        Layout.minimumHeight: 48
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: MiwlScrollBar {}
        MiwlArea {
            id: passage
            objectName: viewport.objectName + "Text"
            Accessible.name: viewport.label
            readOnly: true
            textFormat: TextEdit.PlainText
            selectionColor: viewport.highlight
            padding: 14
            background: Rectangle {
                radius: 12
                color: "#f7f8f5"
                border.color: passage.activeFocus ? "#245dc9" : "#e4e7df"
            }
        }
    }
    contentItem: ColumnLayout {
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            spacing: 14
            Label {
                text: "Quotation review"
                font.pixelSize: 24
                font.weight: Font.DemiBold
                color: "#242723"
                Layout.fillWidth: true
            }
            Label {
                objectName: "reviewSummary"
                visible: review.rows.length > 0
                text: review.matched + " of " + review.rows.length + " matched"
                color: "#3b5141"
                font.pixelSize: 14
                font.weight: Font.Medium
            }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#e5e7e1" }
        ColumnLayout {
            visible: !review.rows.length
            Layout.fillHeight: true
            Layout.fillWidth: true
            spacing: 8
            Item { Layout.fillHeight: true }
            Label {
                objectName: "reviewMessage"
                Layout.alignment: Qt.AlignHCenter
                text: review.loading ? "Checking imported copies…" : review.error || "No Miwl quotations found"
                color: review.error ? "#a03535" : "#242723"
                font.pixelSize: 17
                font.weight: Font.DemiBold
            }
            Label {
                visible: !review.loading && !review.error
                Layout.alignment: Qt.AlignHCenter
                text: "Use “Insert quotation in draft” in Sources and keep the source lines and hash."
                color: "#666b63"
                font.pixelSize: 14
            }
            Item { Layout.fillHeight: true }
        }
        RowLayout {
            visible: review.rows.length > 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 20
            ListView {
                id: list
                objectName: "reviewList"
                Layout.preferredWidth: 268
                Layout.fillHeight: true
                clip: true
                spacing: 5
                model: review.rows
                keyNavigationEnabled: true
                ScrollBar.vertical: MiwlScrollBar {}
                delegate: ItemDelegate {
                    id: row
                    required property var modelData
                    required property int index
                    objectName: "reviewRow" + index
                    width: list.width - 10
                    height: 76
                    padding: 13
                    highlighted: ListView.isCurrentItem
                    hoverEnabled: true
                    Accessible.name: title.text + ", " + state.text
                    onClicked: { list.currentIndex = index; list.forceActiveFocus(); }
                    background: Rectangle {
                        color: row.highlighted ? "#edf3ff" : row.hovered ? "#f6f7f4" : "transparent"
                        border.color: row.highlighted ? "#abc5f0" : "transparent"
                        radius: 12
                    }
                    contentItem: ColumnLayout {
                        spacing: 5
                        Label {
                            id: title
                            Layout.fillWidth: true
                            text: (row.index + 1) + ".  " + (row.modelData.name || "Missing source details")
                            textFormat: Text.PlainText
                            font.weight: Font.DemiBold
                            font.pixelSize: 14
                            color: "#242723"
                            elide: Text.ElideMiddle
                        }
                        RowLayout {
                            spacing: 6
                            Rectangle {
                                width: 7; height: 7; radius: 4
                                color: row.modelData.status === "matched" ? "#32805e" : "#c47a1e"
                            }
                            Label {
                                id: state
                                text: review.labels[row.modelData.status]
                                color: row.modelData.status === "matched" ? "#216346" : "#8a5009"
                                font.pixelSize: 12
                            }
                            Label {
                                visible: row.modelData.first > 0
                                Layout.fillWidth: true
                                text: "·  " + (row.modelData.first === row.modelData.last
                                        ? "Line " + row.modelData.first
                                        : "Lines " + row.modelData.first + "–" + row.modelData.last)
                                color: "#60695e"
                                elide: Text.ElideRight
                                font.pixelSize: 12
                            }
                        }
                    }
                }
            }
            Rectangle { implicitWidth: 1; Layout.fillHeight: true; color: "#e5e7e1" }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10
                Label {
                    Layout.fillWidth: true
                    text: review.entry ? review.entry.name || "Incomplete citation" : ""
                    elide: Text.ElideMiddle
                    textFormat: Text.PlainText
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    color: "#242723"
                }
                Label {
                    objectName: "reviewGuidance"
                    Layout.fillWidth: true
                    text: review.entry ? review.guidance[review.entry.status] : ""
                    color: "#525b53"
                    font.pixelSize: 14
                    wrapMode: Text.Wrap
                }
                Label {
                    Layout.topMargin: 6
                    text: "In your draft"
                    color: "#242723"
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }
                Passage {
                    objectName: "reviewDraftPassage"
                    label: "Quotation in draft"
                    mark: review.entry ? review.entry.draft_mark : []
                    highlight: "#ffdfa9"
                    text: review.entry ? review.entry.text || "Quotation text missing" : ""
                }
                Label {
                    visible: original.visible
                    text: "Imported copy  ·  surrounding text"
                    color: "#242723"
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }
                Passage {
                    id: original
                    objectName: "reviewSourcePassage"
                    label: "Imported source context"
                    mark: review.entry ? review.entry.source_mark : []
                    text: review.entry ? review.entry.excerpt : ""
                    visible: text.length > 0
                }
            }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#e5e7e1" }
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Label {
                Layout.fillWidth: true
                text: "Only cited imports on this Mac are checked. Original files stay closed."
                wrapMode: Text.Wrap
                color: "#666b63"
                font.pixelSize: 12
            }
            ReviewAction {
                objectName: "closeReview"
                text: review.loading ? "Cancel" : "Close"
                onClicked: review.close()
            }
            ReviewAction {
                objectName: "locateQuote"
                text: "Show in draft"
                primary: true
                visible: review.entry !== null
                onClicked: {
                    const selected = review.entry;
                    review.close();
                    review.locate(selected.start, selected.end);
                }
            }
        }
    }
}
