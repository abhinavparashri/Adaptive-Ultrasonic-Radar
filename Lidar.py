import tkinter as tk
from tkinter import messagebox

import serial
import threading
import time
import math
import statistics

from collections import defaultdict, deque


# ==================================================
# CONFIGURATION
# ==================================================

COM_PORT = "COM3"
BAUD_RATE = 9600

MIN_DISTANCE = 5
MAX_DISTANCE = 400

ANGLE_GROUP = 5

OBJECT_LIFETIME = 6.0

# Confidence settings
MIN_SAMPLES = 3
MAX_HISTORY = 8

# Rescan settings
RESCAN_COOLDOWN = 2.5
RESCAN_STD_LIMIT = 8.0

# Display settings
LABEL_INTERVAL = 30


# ==================================================
# SMART RADAR
# ==================================================

class SmartRadar:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Adaptive Confidence-Based Ultrasonic Radar"
        )

        self.root.geometry("1170x850")
        self.root.configure(bg="#06151c")

        self.running = True

        self.lock = threading.Lock()
        self.serial_lock = threading.Lock()

        # Recent distance samples per angle
        self.samples = defaultdict(
            lambda: deque(maxlen=MAX_HISTORY)
        )

        # Object data:
        # angle: distance, confidence, timestamp, count
        self.objects = {}

        self.last_rescan = {}

        self.valid_readings = 0
        self.rescan_count = 0

        self.latest_data = "Waiting for Arduino..."
        self.latest_angle = 90

        # ================= SERIAL =================

        try:

            self.arduino = serial.Serial(
                COM_PORT,
                BAUD_RATE,
                timeout=1
            )

            time.sleep(2)

            self.arduino.reset_input_buffer()

        except Exception as error:

            messagebox.showerror(
                "Connection Error",
                f"Cannot connect to {COM_PORT}\n\n{error}"
            )

            root.destroy()
            return

        # ================= CANVAS =================

        self.canvas = tk.Canvas(
            root,
            bg="#06151c",
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        # ================= THREAD =================

        self.reader_thread = threading.Thread(
            target=self.read_serial,
            daemon=True
        )

        self.reader_thread.start()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

        self.draw_radar()

    # ==================================================
    # CONFIDENCE CALCULATION
    # ==================================================

    def calculate_confidence(self, values):

        count = len(values)

        if count == 0:
            return 0.0

        # Confidence increases with repeated measurements
        sample_support = min(
            1.0,
            count / MIN_SAMPLES
        )

        # Consistency of measurements
        if count >= 2:

            spread = statistics.pstdev(values)

        else:

            spread = 0.0

        consistency = max(
            0.0,
            1.0 - spread / 25.0
        )

        confidence = (
            sample_support * consistency
        )

        return max(
            0.0,
            min(1.0, confidence)
        )

    # ==================================================
    # ADAPTIVE RESCAN
    # ==================================================

    def request_rescan(self, angle):

        current_time = time.time()

        last_time = self.last_rescan.get(
            angle,
            0
        )

        if current_time - last_time < RESCAN_COOLDOWN:
            return

        command = f"R,{angle}\n"

        try:

            with self.serial_lock:

                self.arduino.write(
                    command.encode("utf-8")
                )

            self.last_rescan[angle] = current_time

            with self.lock:
                self.rescan_count += 1

        except Exception as error:

            print("Rescan command error:", error)

    # ==================================================
    # SERIAL READER
    # ==================================================

    def read_serial(self):

        while self.running:

            try:

                line = self.arduino.readline().decode(
                    "utf-8",
                    errors="ignore"
                ).strip()

                if not line:
                    continue

                # Arduino format:
                # D,angle,distance
                # Example: D,116,48.12

                parts = line.split(",")

                if len(parts) != 3:
                    continue

                if parts[0] != "D":
                    continue

                angle = int(parts[1].strip())

                distance = float(parts[2].strip())

                if not 0 <= angle <= 180:
                    continue

                current_time = time.time()

                with self.lock:

                    self.latest_data = (
                        f"{angle},{distance:.2f}"
                    )

                    self.latest_angle = angle

                # Invalid measurement
                if not MIN_DISTANCE <= distance <= MAX_DISTANCE:

                    display_angle = (
                        angle // ANGLE_GROUP
                    ) * ANGLE_GROUP

                    self.request_rescan(
                        display_angle
                    )

                    continue

                # Group nearby angles
                display_angle = (
                    angle // ANGLE_GROUP
                ) * ANGLE_GROUP

                with self.lock:

                    history = self.samples[
                        display_angle
                    ]

                    history.append(distance)

                    values = list(history)

                    confidence = (
                        self.calculate_confidence(
                            values
                        )
                    )

                    # Median filters occasional noisy readings
                    filtered_distance = statistics.median(
                        values
                    )

                    spread = (
                        statistics.pstdev(values)
                        if len(values) >= 2
                        else 0.0
                    )

                    self.objects[display_angle] = (
                        filtered_distance,
                        confidence,
                        current_time,
                        len(values)
                    )

                    self.valid_readings += 1

                # Rescan if confidence is low
                if (
                    confidence < 0.65
                    or spread > RESCAN_STD_LIMIT
                ):

                    self.request_rescan(
                        display_angle
                    )

            except (ValueError, UnicodeDecodeError):
                continue

            except serial.SerialException:

                print("Serial connection lost.")
                break

            except Exception as error:

                print("Reader error:", error)

    # ==================================================
    # RADAR DISPLAY
    # ==================================================

    def draw_radar(self):

        self.canvas.delete("all")

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width < 100:
            width = 1170

        if height < 100:
            height = 850

        center_x = width // 2
        center_y = height - 100

        radius = min(
            width * 0.43,
            height * 0.58
        )

        # ================= HEADER =================

        self.canvas.create_text(
            center_x,
            40,
            text="ADAPTIVE ULTRASONIC RADAR",
            fill="#00ffd5",
            font=("Arial", 27, "bold")
        )

        self.canvas.create_text(
            center_x,
            82,
            text=f"COM PORT: {COM_PORT}",
            fill="#d5f7ff",
            font=("Arial", 14)
        )

        # ================= DATA =================

        with self.lock:

            raw_data = self.latest_data
            reading_count = self.valid_readings
            rescans = self.rescan_count
            sweep_angle = self.latest_angle

            current_objects = dict(
                self.objects
            )

        self.canvas.create_text(
            15,
            125,
            anchor="w",
            text=f"RAW DATA: {raw_data}",
            fill="#d5f7ff",
            font=("Consolas", 12)
        )

        self.canvas.create_text(
            15,
            155,
            anchor="w",
            text=f"VALID READINGS: {reading_count}",
            fill="#00ffd5",
            font=("Consolas", 12)
        )

        self.canvas.create_text(
            15,
            185,
            anchor="w",
            text=f"ADAPTIVE RESCANS: {rescans}",
            fill="#00ffd5",
            font=("Consolas", 12)
        )

        current_time = time.time()

        visible_objects = {
            angle: data
            for angle, data in current_objects.items()
            if current_time - data[2] <= OBJECT_LIFETIME
        }

        status = (
            "OBJECTS MAPPED"
            if visible_objects
            else "SCANNING..."
        )

        self.canvas.create_text(
            center_x,
            125,
            text=status,
            fill="#ff4d6d",
            font=("Arial", 16, "bold")
        )

        # ================= RADAR RINGS =================

        for distance in range(
            50,
            MAX_DISTANCE + 1,
            50
        ):

            ring_radius = (
                radius * distance / MAX_DISTANCE
            )

            self.canvas.create_arc(
                center_x - ring_radius,
                center_y - ring_radius,
                center_x + ring_radius,
                center_y + ring_radius,
                start=0,
                extent=180,
                style="arc",
                outline="#15534f",
                width=1
            )

            self.canvas.create_text(
                center_x,
                center_y - ring_radius,
                text=f"{distance} cm",
                fill="#65bdb0",
                font=("Arial", 10)
            )

        # ================= ANGLE LINES =================

        for angle in range(0, 181, 30):

            radians = math.radians(angle)

            x = (
                center_x
                + radius * math.cos(radians)
            )

            y = (
                center_y
                - radius * math.sin(radians)
            )

            self.canvas.create_line(
                center_x,
                center_y,
                x,
                y,
                fill="#15534f",
                width=1
            )

            label_x = (
                center_x
                + (radius + 25)
                * math.cos(radians)
            )

            label_y = (
                center_y
                - (radius + 25)
                * math.sin(radians)
            )

            self.canvas.create_text(
                label_x,
                label_y,
                text=f"{angle}°",
                fill="#65bdb0",
                font=("Arial", 11)
            )

        # ================= SWEEP LINE =================

        sweep_radians = math.radians(
            sweep_angle
        )

        sweep_x = (
            center_x
            + radius * math.cos(sweep_radians)
        )

        sweep_y = (
            center_y
            - radius * math.sin(sweep_radians)
        )

        self.canvas.create_line(
            center_x,
            center_y,
            sweep_x,
            sweep_y,
            fill="#00ffd5",
            width=2
        )

        # ================= OBJECTS =================

        for angle, data in visible_objects.items():

            distance, confidence, timestamp, count = data

            # Wait for repeated readings
            if count < 2:
                continue

            object_radius = (
                radius * distance / MAX_DISTANCE
            )

            radians = math.radians(angle)

            object_x = (
                center_x
                + object_radius * math.cos(radians)
            )

            object_y = (
                center_y
                - object_radius * math.sin(radians)
            )

            # Confidence-based dot color
            if confidence >= 0.75:

                dot_color = "#00ff88"

            elif confidence >= 0.45:

                dot_color = "#ffff55"

            else:

                dot_color = "#ff4455"

            # Object dot
            self.canvas.create_oval(
                object_x - 7,
                object_y - 7,
                object_x + 7,
                object_y + 7,
                fill=dot_color,
                outline="#ffffff",
                width=1
            )

            # Label only every 30 degrees
            if angle % LABEL_INTERVAL == 0:

                label_text = (
                    f"{distance:.1f} cm\n"
                    f"Confidence: {confidence * 100:.0f}%"
                )

                self.canvas.create_text(
                    object_x,
                    object_y - 30,
                    text=label_text,
                    fill="#d5f7ff",
                    font=("Arial", 9, "bold")
                )

        # ================= CLEANUP =================

        with self.lock:

            expired = [
                angle
                for angle, data in self.objects.items()
                if current_time - data[2] > OBJECT_LIFETIME
            ]

            for angle in expired:

                self.objects.pop(
                    angle,
                    None
                )

                self.samples.pop(
                    angle,
                    None
                )

        # Refresh display
        if self.running:

            self.root.after(
                50,
                self.draw_radar
            )

    # ==================================================
    # CLOSE
    # ==================================================

    def close(self):

        self.running = False

        try:
            self.arduino.close()
        except Exception:
            pass

        self.root.destroy()


# ==================================================
# START
# ==================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = SmartRadar(root)

    root.mainloop()