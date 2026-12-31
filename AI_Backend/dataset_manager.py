"""Desktop dataset manager. No sensor hardware is required for this stage."""
import argparse
import json
import sys
from pathlib import Path
from contextlib import closing
from datetime import datetime
from PySide6.QtCore import Qt, QTimer, QProcess, QPointF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QLabel,QPushButton,QLineEdit,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,
    QFileDialog,QMessageBox,QInputDialog,QPlainTextEdit,QSlider,QAbstractItemView,QSplitter)
from dataset import DEFAULT_DB,ROOT,connect,add_class,label_clip
from storage import folders,store_clip,drain,backup

EDGES=[(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),
       (10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]

class HandPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.frames=[]; self.index=0
        self.setMinimumHeight(240)
    def set_clip(self,clip):
        self.frames=clip.get("frames",[]) if clip else []
        self.index=0;self.update()
    def set_index(self,index):
        self.index=index;self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor("#111827"))
        p.setPen(QColor("#cbd5e1"))
        if not self.frames:
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"Select a motion clip to preview")
            return
        f=self.frames[self.index]
        points=f["landmarks"]
        # Fixed bounds over the whole clip prevent auto-zoom hiding motion.
        allp=[point for frame in self.frames for point in frame["landmarks"]]
        for view,(vertical,title) in enumerate(((2,"Top: X / Z"),(1,"Side: X / Y"))):
            w=self.width()/2;h=self.height();x0=view*w
            xs=[v[0] for v in allp];ys=[v[vertical] for v in allp]
            cx=(max(xs)+min(xs))/2;cy=(max(ys)+min(ys))/2
            scale=min(max(w-40,1)/max(max(xs)-min(xs),.02),
                      max(h-65,1)/max(max(ys)-min(ys),.02))
            def pos(v):
                return QPointF(x0+w/2+(v[0]-cx)*scale,h/2+12-(v[vertical]-cy)*scale)
            p.setPen(QColor("#cbd5e1"));p.drawText(int(x0+12),22,title)
            p.setPen(QPen(QColor("#60a5fa"),2))
            for a,b in EDGES:p.drawLine(pos(points[a]),pos(points[b]))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#4ade80"))
            for v in points:p.drawEllipse(pos(v),3.5,3.5)

class Manager(QMainWindow):
    def __init__(self,path):
        super().__init__()
        self.path=Path(path).resolve()
        folders(self.path)
        with closing(connect(self.path)): pass
        self.current=None; self.clip=None; self.proc=None;self.started_at=0
        self.setWindowTitle("PianoStudio3D | Dataset Manager")
        self.resize(1200,790)
        root=QWidget();self.setCentralWidget(root);layout=QVBoxLayout(root)
        self.location=QLabel(str(self.path));self.location.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(QLabel("LOCAL DATASET STORAGE"));layout.addWidget(self.location)
        self.summary=QLabel();layout.addWidget(self.summary)
        actions=QHBoxLayout();layout.addLayout(actions)
        for title,fn in [("New class",self.new_class),("Import JSON",self.import_files),
                         ("Scan sensor inbox",self.scan),("Backup database",self.do_backup),
                         ("Export selected JSON",self.export_clip)]:
            b=QPushButton(title);b.clicked.connect(fn);actions.addWidget(b)
        filters=QHBoxLayout();layout.addLayout(filters)
        self.filter=QComboBox();self.filter.currentIndexChanged.connect(self.refresh_table)
        filters.addWidget(QLabel("Class filter"));filters.addWidget(self.filter)
        self.search=QLineEdit();self.search.setPlaceholderText("Search participant / session / exercise")
        self.search.textChanged.connect(self.refresh_table);filters.addWidget(self.search,1)
        self.table=QTableWidget(0,7);self.table.setHorizontalHeaderLabels(
            ["Clip ID","Participant","Session","Exercise","Hand","Source","Class"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.select_clip)
        split=QSplitter(Qt.Orientation.Vertical);layout.addWidget(split,1);split.addWidget(self.table)
        pane=QWidget();pv=QVBoxLayout(pane);split.addWidget(pane)
        self.preview=HandPreview();pv.addWidget(self.preview)
        bar=QHBoxLayout();pv.addLayout(bar)
        self.play_button=QPushButton("Play");self.play_button.clicked.connect(self.toggle_play);bar.addWidget(self.play_button)
        self.slider=QSlider(Qt.Orientation.Horizontal);self.slider.setRange(0,0)
        self.slider.valueChanged.connect(self.scrub);bar.addWidget(self.slider,1)
        self.frame_info=QLabel("No clip");bar.addWidget(self.frame_info)
        self.play_timer=QTimer(self);self.play_timer.timeout.connect(self.advance)
        labels=QHBoxLayout();pv.addLayout(labels)
        self.label_class=QComboBox();labels.addWidget(self.label_class)
        self.reviewer=QLineEdit();self.reviewer.setPlaceholderText("Reviewer ID");labels.addWidget(self.reviewer)
        b=QPushButton("Confirm label");b.clicked.connect(self.review);labels.addWidget(b)
        train=QHBoxLayout();layout.addLayout(train)
        self.exercise=QLineEdit("five_finger_c");train.addWidget(QLabel("Training exercise"));train.addWidget(self.exercise)
        self.hand=QComboBox();self.hand.addItems(["right","left"]);train.addWidget(self.hand)
        self.train_button=QPushButton("Train new model");self.train_button.clicked.connect(self.train);train.addWidget(self.train_button)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumBlockCount(1000);self.log.setMaximumHeight(115);layout.addWidget(self.log)
        self.timer=QTimer(self);self.timer.timeout.connect(self.scan);self.timer.start(2500)
        self.refresh_classes();self.refresh_table()
        self.observer=connect(self.path)
        self.data_version=self.observer.execute('PRAGMA data_version').fetchone()[0]
    def error(self,e): QMessageBox.warning(self,"Dataset Manager",str(e))
    def refresh_classes(self):
        old=self.filter.currentData(); old_label=self.label_class.currentText()
        self.filter.blockSignals(True);self.filter.clear()
        self.filter.addItem("All classes",None);self.filter.addItem("Unlabeled","")
        self.label_class.clear()
        with closing(connect(self.path)) as db:
            for row in db.execute("SELECT name FROM classes ORDER BY id"):
                self.filter.addItem(row["name"],row["name"]);self.label_class.addItem(row["name"])
        index=self.filter.findData(old);self.filter.setCurrentIndex(max(0,index));self.filter.blockSignals(False)
        index=self.label_class.findText(old_label)
        if index>=0:self.label_class.setCurrentIndex(index)
    def refresh_table(self,*_):
        old=self.current
        q="""SELECT clips.*,classes.name AS label FROM clips LEFT JOIN classes ON clips.class_id=classes.id"""
        filters=[];args=[];selected=self.filter.currentData()
        if selected=="":filters.append("clips.class_id IS NULL")
        elif selected is not None:filters.append("classes.name=?");args.append(selected)
        s=self.search.text().strip()
        if s:
            filters.append("(participant_id LIKE ? OR session_id LIKE ? OR exercise LIKE ?)")
            args.extend(["%"+s+"%"]*3)
        if filters:q+=" WHERE "+" AND ".join(filters)
        q+=" ORDER BY created_at DESC,id"
        with closing(connect(self.path)) as db:
            rows=db.execute(q,args).fetchall()
            totals=db.execute("""SELECT COUNT(*),COALESCE(SUM(class_id IS NULL),0),
                COALESCE(SUM(source='synthetic'),0),COUNT(DISTINCT participant_id) FROM clips""").fetchone()
            classes=db.execute("SELECT COUNT(*) FROM classes").fetchone()[0]
        self.summary.setText(f"Classes: {classes}   |   Clips: {totals[0]}   |   Unlabeled: {totals[1]}   |   Synthetic: {totals[2]}   |   Participant IDs: {totals[3]}")
        self.table.blockSignals(True);self.table.setRowCount(len(rows));chosen=-1
        for i,row in enumerate(rows):
            for j,k in enumerate(("id","participant_id","session_id","exercise","hand","source","label")):
                self.table.setItem(i,j,QTableWidgetItem(str(row[k] or "Unlabeled")))
            if row["id"]==old:chosen=i
        self.table.clearSelection()
        if chosen>=0:self.table.selectRow(chosen)
        self.table.blockSignals(False)
        if chosen<0:self.select_clip()
    def select_clip(self):
        self.play_timer.stop();self.play_button.setText("Play")
        selected=self.table.selectedItems();self.current=None;self.clip=None
        if selected:
            self.current=self.table.item(selected[0].row(),0).text()
            with closing(connect(self.path)) as db:
                r=db.execute("""SELECT clips.*,classes.name AS label FROM clips LEFT JOIN classes
                    ON clips.class_id=classes.id WHERE clips.id=?""",(self.current,)).fetchone()
            if r:
                self.clip=json.loads(r["payload"])
                if r["label"]:self.label_class.setCurrentText(r["label"])
        self.preview.set_clip(self.clip)
        self.slider.setRange(0,len(self.preview.frames)-1 if self.clip else 0)
        self.slider.setValue(0);self.scrub(0)
    def scrub(self,i):
        self.preview.set_index(i)
        self.frame_info.setText(f"Frame {i+1}/{len(self.preview.frames)} | {self.preview.frames[i]['t_ms']:.0f} ms" if self.preview.frames else "No clip")
    def toggle_play(self):
        if not self.preview.frames:return
        if self.play_timer.isActive():
            self.play_timer.stop();self.play_button.setText("Play");return
        if self.slider.value()==self.slider.maximum():self.slider.setValue(0)
        self.play_button.setText("Pause");self.schedule_next()
    def schedule_next(self):
        i=self.slider.value()
        if i>=self.slider.maximum():
            self.play_timer.stop();self.play_button.setText("Play");return
        frames=self.preview.frames
        self.play_timer.start(max(1,round(frames[i+1]["t_ms"]-frames[i]["t_ms"])))
    def advance(self):
        self.slider.setValue(min(self.slider.maximum(),self.slider.value()+1));self.schedule_next()
    def new_class(self):
        name,ok=QInputDialog.getText(self,"New class","Class name (snake_case)")
        if not ok:return
        desc,ok=QInputDialog.getText(self,"Class description","Teacher-defined criteria")
        if not ok:return
        try:
            with closing(connect(self.path)) as db:add_class(db,name.strip(),desc)
            self.refresh_classes();self.refresh_table()
        except Exception as e:self.error(e)
    def import_files(self):
        paths,_=QFileDialog.getOpenFileNames(self,"Import motion JSON","","JSON (*.json)")
        for name in paths:
            try:
                with closing(connect(self.path)) as db:sid,new=store_clip(db,json.loads(Path(name).read_text(encoding="utf-8")))
                self.log.appendPlainText(f"{'Imported' if new else 'Duplicate'}: {sid}")
            except Exception as e:self.log.appendPlainText(f"Rejected {Path(name).name}: {e}")
        self.refresh_table()
    def scan(self):
        try:
            results=drain(self.path)
            for status,name,detail in results:self.log.appendPlainText(f"{status}: {name} | {detail}")
            version=self.observer.execute("PRAGMA data_version").fetchone()[0]
            if results or version!=self.data_version:
                self.data_version=version
                self.refresh_classes();self.refresh_table()
        except Exception as e:self.log.appendPlainText(str(e))
    def review(self):
        if not self.current:return self.error("Select a clip first")
        try:
            with closing(connect(self.path)) as db:label_clip(db,self.current,self.label_class.currentText(),self.reviewer.text())
            self.refresh_table();self.log.appendPlainText("Label saved. Synthetic samples remain excluded from training.")
        except Exception as e:self.error(e)
    def do_backup(self):
        try:
            p=backup(self.path);self.log.appendPlainText(f"Backup: {p}")
        except Exception as e:self.error(e)
    def export_clip(self):
        if not self.clip:return self.error("Select a clip first")
        file,_=QFileDialog.getSaveFileName(self,"Export motion",self.current+".json","JSON (*.json)")
        if file:
            try:Path(file).write_text(json.dumps(self.clip,indent=2),encoding="utf-8")
            except OSError as e:self.error(e)
    def train(self):
        if self.proc and self.proc.state()!=QProcess.ProcessState.NotRunning:return
        if not self.exercise.text().strip():return self.error("Exercise is required")
        out=self.path.parent/"models"/("model_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".joblib")
        self.proc=QProcess(self);self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(lambda:self.log.appendPlainText(bytes(self.proc.readAllStandardOutput()).decode("utf-8",errors="replace").rstrip()))
        self.proc.finished.connect(lambda code,status:(self.train_button.setEnabled(True),self.log.appendPlainText(f"Training exit code: {code}")))
        self.proc.errorOccurred.connect(lambda err:(self.train_button.setEnabled(True),self.log.appendPlainText(self.proc.errorString())))
        self.train_button.setEnabled(False)
        self.proc.start(sys.executable,[str(ROOT/"train.py"),"--db",str(self.path),"--exercise",self.exercise.text().strip(),"--hand",self.hand.currentText(),"--output",str(out)])
    def closeEvent(self,event):
        if self.proc and self.proc.state()!=QProcess.ProcessState.NotRunning:
            self.error("Training is running. Close after it finishes.");event.ignore();return
        self.observer.close()
        super().closeEvent(event)

def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,default=DEFAULT_DB);a=p.parse_args()
    app=QApplication(sys.argv[:1]);win=Manager(a.db);win.show();sys.exit(app.exec())

if __name__=="__main__":main()
