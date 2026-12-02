# 🚀 Adaptive Ultrasonic Radar

### A Low-Cost Adaptive Ultrasonic Scanning System with Confidence-Based Object Detection and Dynamic Rescanning

An intelligent, low-cost ultrasonic radar system built using **Arduino Uno, HC-SR04 ultrasonic sensor, servo motor, and Python**.

This project explores adaptive scanning by combining real-time distance measurement, confidence-based detection, and dynamic rescanning of uncertain areas.

The system visualizes detected objects on a Python-based radar interface, displaying their estimated distance and measurement confidence.

## ✨ Features

- Real-time ultrasonic scanning
- 180-degree servo-based scanning
- Python-based radar visualization
- Confidence-based object detection
- Adaptive rescanning of uncertain measurements
- Median-based distance filtering
- Real-time object mapping
- Low-cost hardware implementation


## ⚙️ How It Works

1. The servo moves the ultrasonic sensor across a scanning range.
2. The HC-SR04 measures the distance to objects.
3. Arduino sends angle and distance measurements to Python through serial communication.
4. Python processes recent measurements and calculates a confidence index.
5. Uncertain or inconsistent measurements can trigger additional scans.
6. The radar interface displays detected objects using distance and confidence information.

## 🧠 Adaptive Detection Concept

Unlike a basic fixed-angle radar, this prototype uses recent measurement consistency to estimate detection confidence.

The system requests additional measurements when readings are uncertain or inconsistent.

The current confidence score is a **heuristic confidence index**, not a statistically calibrated probability.

## 📊 Research Objective

To investigate whether confidence-based measurement filtering and adaptive rescanning can improve the reliability of a low-cost ultrasonic scanning system compared with fixed-angle scanning.

## 🚀 Future Improvements

- Improved object clustering
- Reduced overlapping labels
- Object tracking across scans
- More advanced confidence estimation
- Adjustable scanning speed through the interface
- Experimental comparison of fixed and adaptive scanning
- Improved detection of multiple objects

## 🎓 Project Information

**Project Domain:** Robotics and Automation  
**Technologies:** Arduino, Embedded C++, Python, Ultrasonic Sensing  
**Project Type:** Hardware + Software  
**Development Status:** Prototype

## 👨‍💻 Author

Robotics & Automation Engineering Student

Interested in robotics, embedded systems, intelligent sensing, and low-cost automation.

---

⭐ If you find this project interesting, feel free to explore the repository and follow its development.
