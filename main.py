#!/usr/bin/env python3
import tkinter as tk
from tkinter import font
import csv
import argparse
from datetime import datetime, time
import os
try:
    from PIL import Image
except Exception:
    Image = None
try:
    import pytesseract
except Exception:
    pytesseract = None
import re


class Event:
    def __init__(self, start: time, name: str, day: str = None, duration: int = None):
        self.start = start
        self.name = name
        self.day = day  # 'FR' or 'SA' or None
        self.duration = duration  # minutes

    def __repr__(self):
        return f"Event({self.day},{self.start}, {self.name}, {self.duration}min)"


def parse_time(s: str):
    s = s.strip()
    m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if not m:
        raise ValueError(f"Can't parse time: {s}")
    h = int(m.group(1))
    mi = int(m.group(2))
    return time(hour=h, minute=mi)


def load_schedule_csv(path):
    events = []
    current_day = None
    day_map = {
        'perjantai': 'FR', 'pe': 'FR', 'friday': 'FR', 'fr': 'FR',
        'lauantai': 'SA', 'la': 'SA', 'saturday': 'SA', 'sa': 'SA'
    }

    # Try reading as UTF-8 first (recommended). If that fails (common on Windows
    # when the file is created on a different system/encoding), fall back to
    # cp1252 which is the common Windows ANSI encoding. This prevents mojibake
    # like 'KÄTILÖT' -> 'KÃ„TILÃ–T'.
    try:
        with open(path, newline='', encoding='utf-8') as f:
            rows = list(csv.reader(f))
    except UnicodeDecodeError:
        with open(path, newline='', encoding='cp1252') as f:
            rows = list(csv.reader(f))

    for raw in rows:
        # reader returns list; reconstruct original line for comment checks
        line = ','.join(raw).strip()
        if not line:
            continue
        # Comment-based day headers starting with '#'
        if line.startswith('#'):
            l = line.lstrip('#').strip().lower()
            for k, v in day_map.items():
                if k in l:
                    current_day = v
                    break
            continue

        # split parts
        if len(raw) == 1:
            parts = re.split(r"\s*-\s*|\t|,", raw[0])
        else:
            parts = raw

        t = None
        name = None
        duration = None

        for p in parts:
            p = p.strip()
            try:
                t = parse_time(p)
            except Exception:
                # Check if it's a duration (number optionally followed by 'min')
                m = re.match(r'^(\d+)\s*(?:min)?$', p, re.IGNORECASE)
                if m:
                    duration = int(m.group(1))
                elif p:
                    if name:
                        name += " " + p
                    else:
                        name = p

        if t and name:
            events.append(Event(t, name.strip(), day=current_day, duration=duration))

    events.sort(key=lambda e: (e.day or '', e.start.hour, e.start.minute))
    return events


def ocr_extract_events(image_path):
    if not pytesseract or not Image:
        raise RuntimeError("OCR not available: install pillow and pytesseract and ensure tesseract is installed on your system")
    img = Image.open(image_path)
    txt = pytesseract.image_to_string(img, lang='eng')
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    events = []
    time_re = re.compile(r"(\d{1,2}:\d{2})")
    duration_re = re.compile(r"(\d+)\s*(?:min)?", re.IGNORECASE)
    for line in lines:
        times = time_re.findall(line)
        if times:
            t = parse_time(times[0])
            # remove the time from the line to get name
            name = time_re.sub('', line).strip(' -–:')
            # Extract duration if present
            duration = None
            duration_match = duration_re.search(name)
            if duration_match:
                duration = int(duration_match.group(1))
                name = duration_re.sub('', name).strip()
            if not name:
                name = line
            events.append(Event(t, name, duration=duration))
    events.sort(key=lambda e: (e.start.hour, e.start.minute))
    return events


def current_event_for_now(events, now_time: time):
    if not events:
        return None, None
    # events sorted ascending
    for i, ev in enumerate(events):
        start = ev.start
        end = events[i+1].start if i+1 < len(events) else time(23, 59, 59)
        if (start <= now_time) and (now_time < end):
            next_ev = events[i+1] if i+1 < len(events) else None
            return ev, next_ev
    # if before first event, return first as upcoming
    if now_time < events[0].start:
        return None, events[0]
    # otherwise return last and no next
    return events[-1], None


class ClockApp:
    def __init__(self, root, events):
        self.root = root
        self.events = events
        root.title("Kellonäyttö")
        root.attributes('-fullscreen', True)
        root.configure(bg='black')

        # Main layout: vertical stacking
        main_frame = tk.Frame(root, bg='black')
        main_frame.pack(fill='both', expand=True)

        # TOP: Clock time (72pt)
        self.time_label = tk.Label(main_frame, text='', fg='white', bg='black')
        self.time_label.pack(expand=True, fill='both')
        self.time_font = font.Font(family='Helvetica', size=222, weight='bold')
        self.time_label.configure(font=self.time_font)

        # MIDDLE-TOP: Band name (60pt)
        self.band_label = tk.Label(main_frame, text='', fg='white', bg='black')
        self.band_label.pack(expand=True, fill='both')
        self.band_font = font.Font(family='Helvetica', size=96, weight='bold')
        self.band_label.configure(font=self.band_font)

        # MIDDLE: Duration + Time left (48pt)
        self.info_frame = tk.Frame(main_frame, bg='black')
        self.info_frame.pack(expand=True, fill='both')
        
        self.info_start = tk.Label(self.info_frame, text='', fg='white', bg='black')
        self.info_start.pack(side='left', expand=True, padx=20)
        self.info_start_font = font.Font(family='Helvetica', size=72, weight='bold')
        self.info_start.configure(font=self.info_start_font)
        
        self.info_duration = tk.Label(self.info_frame, text='', fg='white', bg='black')
        self.info_duration.pack(side='left', expand=True, padx=20)
        self.info_duration.configure(font=self.info_start_font)
        
        self.info_left = tk.Label(self.info_frame, text='', fg='#FF3333', bg='black')
        self.info_left.pack(side='left', expand=True, padx=20)
        self.info_left.configure(font=self.info_start_font)

        # BOTTOM: Next band (18pt, small gray)
        self.next_label = tk.Label(main_frame, text='', fg='white', bg='black')
        self.next_label.pack(side='bottom', fill='x', padx=20, pady=20)
        self.next_font = font.Font(family='Helvetica', size=32)
        self.next_label.configure(font=self.next_font)

        root.bind('<Escape>', lambda e: root.destroy())

        self.update_loop()

    def update_loop(self):
        now = datetime.now()
        self.time_label.config(text=now.strftime('%H:%M:%S'))
        
        if self.events:
            ev, next_ev = current_event_for_now(self.events, now.time())
            
            if ev:
                display_name = ev.name
                # If band name contains TRA as a token -> show TRA-LAVA instead
                if re.search(r"\bTRA\b", ev.name, re.IGNORECASE):
                    display_name = 'TRA-LAVA'
                self.band_label.config(text=display_name)
                
                # Calculate time elapsed and time left
                elapsed_sec = (now - datetime.combine(now.date(), ev.start)).total_seconds()
                elapsed_min = max(0, int(elapsed_sec / 60))
                time_left_min = max(0, (ev.duration or 0) - elapsed_min) if ev.duration else 0
                
                # Update info labels with colored time left
                self.info_start.config(text=f'Aloitus: {ev.start.strftime("%H:%M")}')
                if ev.duration:
                    self.info_duration.config(text=f'Kesto: {ev.duration}min')
                    self.info_left.config(text=f'Jäljellä: {time_left_min}min')
                else:
                    self.info_duration.config(text='')
                    self.info_left.config(text='')
                
                # Next band
                if next_ev:
                    next_name = next_ev.name
                    if re.search(r"\bTRA\b", next_ev.name, re.IGNORECASE):
                        next_name = 'TRA-LAVA'
                    self.next_label.config(text=f'Seuraavaksi: {next_name} ({next_ev.start.strftime("%H:%M")})')
                else:
                    self.next_label.config(text='')
            else:
                # Before first event
                self.band_label.config(text='')
                self.info_start.config(text='')
                self.info_duration.config(text='')
                self.info_left.config(text='')
                if next_ev:
                    next_name = next_ev.name
                    if re.search(r"\bTRA\b", next_ev.name, re.IGNORECASE):
                        next_name = 'TRA-LAVA'
                    self.next_label.config(text=f'Seuraavaksi: {next_name} ({next_ev.start.strftime("%H:%M")})')
        else:
            self.band_label.config(text='Ei ohjelmaa')
            self.info_start.config(text='')
            self.info_duration.config(text='')
            self.info_left.config(text='')
            self.next_label.config(text='')
        
        self.root.after(250, self.update_loop)


def main():
    parser = argparse.ArgumentParser(description='Kellonäyttö bändiohjelmalle')
    parser.add_argument('--schedule', '-s', help='CSV schedule file (HH:MM,Name per row)', default='schedule.csv')
    parser.add_argument('--ocr-image', help='Image to OCR for schedule (falls back to CSV)')
    parser.add_argument('--simulate', help='Simulate time HH:MM for testing')
    parser.add_argument('--day', help='Valitse päivä: FR (perjantai) tai SA (lauantai)')
    args = parser.parse_args()

    events = []
    if args.ocr_image:
        if os.path.exists(args.ocr_image):
            try:
                events = ocr_extract_events(args.ocr_image)
            except Exception as e:
                print('OCR failed:', e)
        else:
            print('OCR image not found:', args.ocr_image)

    if not events and os.path.exists(args.schedule):
        try:
            events = load_schedule_csv(args.schedule)
        except Exception as e:
            print('Failed to load schedule:', e)

    # Determine selected day
    selected_day = None
    if args.day:
        d = args.day.strip().lower()
        if d in ('fr', 'perjantai', 'pe', 'friday'):
            selected_day = 'FR'
        elif d in ('sa', 'lauantai', 'la', 'saturday'):
            selected_day = 'SA'

    root = tk.Tk()

    # If no day provided, show small selection dialog before fullscreen
    if not selected_day:
        sel = {'day': None}
        sel_win = tk.Toplevel(root)
        sel_win.title('Valitse päivä')
        sel_win.geometry('300x120')
        tk.Label(sel_win, text='Valitse päivä näyttää:', font=('Helvetica', 12)).pack(pady=8)
        def pick_fr():
            sel['day'] = 'FR'
            sel_win.destroy()
        def pick_sa():
            sel['day'] = 'SA'
            sel_win.destroy()
        btnf = tk.Button(sel_win, text='Perjantai', command=pick_fr, width=12)
        btns = tk.Button(sel_win, text='Lauantai', command=pick_sa, width=12)
        btnf.pack(side='left', expand=True, padx=20, pady=10)
        btns.pack(side='right', expand=True, padx=20, pady=10)
        # center and wait for selection
        sel_win.transient(root)
        sel_win.grab_set()
        root.wait_window(sel_win)
        selected_day = sel['day']

    # Filter events by selected day if available
    if selected_day:
        events = [e for e in events if e.day == selected_day]

    app = ClockApp(root, events)

    if args.simulate:
        # Optionally set system clock display by monkeypatching datetime in update loop
        try:
            sh, sm = args.simulate.split(':')
            sim_time = time(int(sh), int(sm))
            # Replace current_event_for_now call by wrapping app.events? Simpler: show simulated time in top label
            def simulated_update():
                sim_now = datetime.combine(datetime.now().date(), sim_time)
                app.time_label.config(text=sim_time.strftime('%H:%M:%S'))
                if app.events:
                    ev, next_ev = current_event_for_now(app.events, sim_time)
                    if ev:
                        display_name = ev.name
                        if re.search(r"\bTRA\b", ev.name, re.IGNORECASE):
                            display_name = 'TRA-LAVA'
                        app.band_label.config(text=display_name)
                        # Calculate time elapsed and time left
                        elapsed_sec = (sim_now - datetime.combine(sim_now.date(), ev.start)).total_seconds()
                        elapsed_min = max(0, int(elapsed_sec / 60))
                        time_left_min = max(0, (ev.duration or 0) - elapsed_min) if ev.duration else 0
                        
                        app.info_start.config(text=f'Aloitus: {ev.start.strftime("%H:%M")}')
                        if ev.duration:
                            app.info_duration.config(text=f'Kesto: {ev.duration}min')
                            app.info_left.config(text=f'Jäljellä: {time_left_min}min')
                        else:
                            app.info_duration.config(text='')
                            app.info_left.config(text='')
                        
                        if next_ev:
                            next_name = next_ev.name
                            if re.search(r"\bTRA\b", next_ev.name, re.IGNORECASE):
                                next_name = 'TRA-LAVA'
                            app.next_label.config(text=f'Seuraavaksi: {next_name} ({next_ev.start.strftime("%H:%M")})')
                    else:
                        app.band_label.config(text='')
                        app.info_start.config(text='')
                        app.info_duration.config(text='')
                        app.info_left.config(text='')
                        if next_ev:
                            next_name = next_ev.name
                            if re.search(r"\bTRA\b", next_ev.name, re.IGNORECASE):
                                next_name = 'TRA-LAVA'
                            app.next_label.config(text=f'Seuraavaksi: {next_name} ({next_ev.start.strftime("%H:%M")})')
                root.after(250, simulated_update)
            root.after(0, simulated_update)
        except Exception as e:
            print('Invalid simulate argument, expected HH:MM')

    root.mainloop()


if __name__ == '__main__':
    main()
