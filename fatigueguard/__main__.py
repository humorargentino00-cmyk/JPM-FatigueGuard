"""Desktop entry point. Camera worker never calls Tk; no image preview or recording."""
import dataclasses
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from .engine import Engine, Config, Calibration, State
from . import settings


class App:
    def __init__(self):
        self.root=tk.Tk()
        self.root.title('JPM-FatigueGuard 1.0')
        self.root.geometry('560x490')
        self.root.protocol('WM_DELETE_WINDOW',self.hide)
        self.messages=queue.Queue()
        self.commands=queue.Queue()
        self.stop=threading.Event()
        self.paused=threading.Event()
        self.data=settings.load()
        self.tray=None
        self.last_alert=0
        self.previous_state=None
        self.calibrating=False
        ttk.Label(self.root,text='JPM-FatigueGuard',font=('Segoe UI',20,'bold')).pack(pady=14)
        self.status=tk.StringVar(value='Sin señal fiable')
        ttk.Label(self.root,textvariable=self.status,font=('Segoe UI',17)).pack(pady=8)
        self.detail=tk.StringVar(value='Iniciando cámara local…')
        ttk.Label(self.root,textvariable=self.detail,wraplength=500).pack(pady=8)
        ttk.Label(self.root,text='Indicadores orientativos. No es un diagnóstico ni un sistema de seguridad.',wraplength=490).pack(pady=8)
        self.sensitivity=tk.StringVar(value=self.data.get('sensitivity','normal'))
        row=ttk.Frame(self.root); row.pack(pady=8)
        ttk.Label(row,text='Sensibilidad: ').pack(side='left')
        combo=ttk.Combobox(row,textvariable=self.sensitivity,values=['low','normal','high'],state='readonly',width=12)
        combo.pack(side='left'); combo.bind('<<ComboboxSelected>>',self.change_sensitivity)
        self.sound=tk.BooleanVar(value=self.data.get('sound',True))
        ttk.Checkbutton(self.root,text='Alertas sonoras',variable=self.sound,command=self.persist).pack()
        self.auto=tk.BooleanVar(value=self.data.get('autostart',False))
        ttk.Checkbutton(self.root,text='Iniciar con Windows (este usuario)',variable=self.auto,command=self.autostart).pack()
        self.cal_button=ttk.Button(self.root,text='Calibrar (10 segundos)',command=self.calibrate); self.cal_button.pack(pady=9)
        ttk.Label(self.root,text='Durante la calibración: mirá la pantalla, ojos abiertos, boca relajada y cabeza recta.',wraplength=490).pack()
        buttons=ttk.Frame(self.root); buttons.pack(pady=14)
        self.pause_button=ttk.Button(buttons,text='Pausar',command=self.pause); self.pause_button.pack(side='left',padx=4)
        ttk.Button(buttons,text='Segundo plano',command=self.hide).pack(side='left',padx=4)
        ttk.Button(buttons,text='Salir',command=self.quit).pack(side='left',padx=4)
        self.start_tray()
        self.worker=threading.Thread(target=self.monitor,daemon=True); self.worker.start()
        self.root.after(100,self.poll)
        if '--background' in sys.argv and self.tray: self.root.withdraw()

    def persist(self):
        self.data.update(sensitivity=self.sensitivity.get(),sound=self.sound.get(),autostart=self.auto.get())
        try: settings.save(self.data)
        except OSError as e: messagebox.showerror('Configuración',str(e))

    def change_sensitivity(self,event=None):
        self.persist(); self.commands.put(('config',None))

    def autostart(self):
        try: settings.set_autostart(self.auto.get())
        except OSError as e:
            self.auto.set(False); messagebox.showerror('Inicio automático',str(e))
        self.persist()

    def calibrate(self):
        if self.paused.is_set(): self.pause()
        self.cal_button.config(state='disabled'); self.calibrating=True
        self.commands.put(('calibrate',None))
        self.status.set('Sin señal fiable')
        self.detail.set('Calibrando: mantené ojos abiertos y postura habitual durante 10 segundos.')

    def pause(self):
        if self.paused.is_set(): self.paused.clear(); self.pause_button.config(text='Pausar')
        else:
            self.paused.set(); self.pause_button.config(text='Reanudar')
            self.commands.put(('cancel_calibration',None))

    def start_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
            image=Image.new('RGB',(64,64),'#17233b'); draw=ImageDraw.Draw(image)
            draw.ellipse((9,20,55,44),outline='#55d7a5',width=5)
            self.tray=pystray.Icon('JPM-FatigueGuard',image,'JPM-FatigueGuard',pystray.Menu(
                pystray.MenuItem('Mostrar',lambda *_:self.messages.put(('show',None)),default=True),
                pystray.MenuItem('Salir',lambda *_:self.messages.put(('quit',None)))))
            threading.Thread(target=self.tray.run,daemon=True).start()
        except Exception:
            self.tray=None

    def hide(self):
        if self.tray: self.root.withdraw()
        else: self.root.iconify()

    def monitor(self):
        camera=None
        calibration=None
        started=0
        try:
            from .vision import Camera
            values=self.data.get('calibration',{})
            if not isinstance(values,dict): values={}
            allowed={'eye_baseline','mouth_baseline','pitch_baseline'}
            try:
                config=Config(sensitivity=self.data.get('sensitivity','normal'),**{k:v for k,v in values.items() if k in allowed})
            except (ValueError,TypeError):
                config=Config()
            engine=Engine(config)
            camera=Camera()
            was_paused=False
            while not self.stop.is_set():
                while not self.commands.empty():
                    cmd,_=self.commands.get_nowait()
                    if cmd=='calibrate': calibration=Calibration(); started=time.monotonic(); engine.reset()
                    elif cmd=='cancel_calibration':
                        if calibration:
                            calibration=None
                            self.messages.put(('calibration_error','Calibración cancelada al pausar.'))
                    elif cmd=='config':
                        config.sensitivity=self.data.get('sensitivity','normal'); engine=Engine(config)
                if self.paused.is_set():
                    if not was_paused:
                        camera.close(); camera=None; engine.reset(); was_paused=True
                        self.messages.put(('paused',None))
                    self.stop.wait(.1); continue
                if was_paused:
                    camera=Camera(); was_paused=False
                sample=camera.read(time.monotonic())
                if calibration:
                    calibration.add(sample)
                    if sample.timestamp-started>=10:
                        try:
                            calibrated=calibration.finish()
                            calibrated.sensitivity=config.sensitivity
                            config=calibrated; engine=Engine(config)
                            self.messages.put(('calibrated',dataclasses.asdict(config)))
                        except ValueError as e: self.messages.put(('calibration_error',str(e)))
                        calibration=None
                else: self.messages.put(('result',engine.update(sample)))
                self.stop.wait(.04)
        except Exception as e:
            self.messages.put(('error',f'{type(e).__name__}: {e}'))
        finally:
            if camera: camera.close()

    def poll(self):
        try:
            while True:
                kind,value=self.messages.get_nowait()
                if kind=='show': self.root.deiconify(); self.root.lift()
                elif kind=='quit': self.quit(); return
                elif kind=='paused': self.status.set('Sin señal fiable'); self.detail.set('Monitoreo pausado. Cámara liberada.')
                elif kind=='error':
                    self.status.set('Sin señal fiable'); self.detail.set(value+' — Cerrá y volvé a abrir la aplicación para reintentar.')
                    self.calibrating=False; self.cal_button.config(state='normal')
                elif kind in ('calibrated','calibration_error'):
                    self.calibrating=False; self.cal_button.config(state='normal')
                    if kind=='calibrated':
                        self.data['calibration']=value; self.persist(); self.detail.set('Calibración guardada localmente.')
                    else: messagebox.showerror('Calibración incompleta',value)
                elif kind=='result':
                    if self.calibrating or self.paused.is_set(): continue
                    self.status.set(value.state.value)
                    self.detail.set(f'{value.reason}\nParpadeos: {value.blink_count} · Bostezos: {value.yawn_count} · Caídas de cabeza: {value.nod_count}')
                    if value.state==State.PREVENTIVE and self.previous_state!=State.PREVENTIVE:
                        self.root.deiconify(); self.root.lift()
                    if value.state in (State.FATIGUE,State.DROWSY) and (self.previous_state!=value.state or time.monotonic()-self.last_alert>30):
                        self.last_alert=time.monotonic()
                        if self.sound.get():
                            if sys.platform=='win32':
                                import winsound
                                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                            else: self.root.bell()
                        self.root.deiconify(); self.root.lift()
                    self.previous_state=value.state
        except queue.Empty: pass
        self.root.after(100,self.poll)

    def quit(self):
        self.stop.set()
        if self.tray: self.tray.stop()
        self.root.destroy()

    def run(self): self.root.mainloop()


if __name__=='__main__': App().run()
