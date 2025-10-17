import requests
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from PIL import Image, ImageTk
import io
import threading
# import time

import os

# Import API key from multiple possible locations so the module can be run
# either as a package or as a standalone script. Fall back to an environment
# variable named OPENWEATHER_API_KEY if no file-based key is available.
API_KEY = None
try:
    # When executed as a package (python -m weather_forcast.weather_app)
    from weather_forecast.secrate import API_KEY as _API_KEY
    API_KEY = _API_KEY
except Exception:
    try:
        # When executed from inside the package directory as a script
        from secrate import API_KEY as _API_KEY
        API_KEY = _API_KEY
    except Exception:
        # Last resort: environment variable
        API_KEY = os.environ.get("OPENWEATHER_API_KEY")


# --- Weather icon URLs from OpenWeatherMap ---
ICON_URL = "http://openweathermap.org/img/wn/{}@2x.png"

# --- Fetch weather data from API ---
def fetch_weather(city):
    if not city.strip():
        messagebox.showwarning("Input Error", "City name cannot be empty!")
        return None

    url = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY}&units=metric"
    try:
        response = requests.get(url)
        data = dict(response.json())
        if response.status_code != 200:
            messagebox.showerror("API Error", data.get("message", "Unable to fetch data."))
            return None
        return data
    except requests.exceptions.RequestException as e:
        messagebox.showerror("Network Error", str(e))
        return None

# --- Load weather icon from URL ---
def get_weather_icon(icon_code):
    try:
        response = requests.get(ICON_URL.format(icon_code))
        img_data = response.content
        img = Image.open(io.BytesIO(img_data)).resize((50, 50))
        return ImageTk.PhotoImage(img)
    except:
        return None

# --- Animated clouds in background for user interface ---
class CloudAnimation:
    def __init__(self, canvas, width, height):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.clouds = []
        for i in range(3):
            x = i * 200
            y = 50 + i * 50
            cloud = self.canvas.create_oval(x, y, x+120, y+60, fill="white", outline="")
            self.clouds.append(cloud)
        self.animate()

    def animate(self):
        for cloud in self.clouds:
            self.canvas.move(cloud, 1, 0)
            pos = self.canvas.coords(cloud)
            if pos[0] > self.width:
                self.canvas.move(cloud, -self.width-150, 0)
        self.canvas.after(50, self.animate)

# --- Display weather forecast cards ---
def display_weather_gui(data):
    for widget in forecast_frame.winfo_children():
        widget.destroy()

    if not data or "list" not in data:
        return

    for item in data.get("list", []):
        date_time = item.get("dt_txt")
        if not date_time:
            continue
        dt_obj = datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S")
        date_str = dt_obj.strftime("%A, %d %B %Y")
        time_str = dt_obj.strftime("%I:%M %p")

        main_data = item.get("main", {})
        temp = main_data.get("temp")
        pressure = main_data.get("pressure")
        humidity = main_data.get("humidity")
        sea_level = main_data.get("sea_level")

        weather_info = item.get("weather", [{}])
        weather_desc = weather_info[0].get("description")
        icon_code = weather_info[0].get("icon")
        icon_img = get_weather_icon(icon_code)

        wind = item.get("wind", {})
        wind_speed = wind.get("speed")

        # Create card frame
        card = tk.Frame(forecast_frame, bg="#449E6C", bd=2, relief="groove")
        card.pack(padx=10, pady=5, fill="x")

        # Weather icon
        if icon_img:
            icon_label = tk.Label(card, image=icon_img, bg="#f0f8ff")
            icon_label.image = icon_img
            icon_label.pack(side=tk.LEFT, padx=10)

        # Forecast details
        text = f"📅 {date_str} | ⏰ {time_str}\n"
        text += f"🌡️ Temp: {temp}°C | 💨 Pressure: {pressure} hPa\n"
        text += f"💧 Humidity: {humidity}% | 🌥️ {weather_desc}\n"
        text += f"🌬️ Wind: {wind_speed} m/s | 🌊 Sea Level: {sea_level}\n"

        label = tk.Label(card, text=text, font=("Arial", 10), justify="left", bg="#f0f8ff")
        label.pack(side=tk.LEFT, padx=10, pady=5)

# --- Threaded fetch to avoid freezing GUI ---
def search_weather():
    city = city_entry.get()
    threading.Thread(target=lambda: display_weather_gui(fetch_weather(city))).start()

# --- Tkinter setup ---
root = tk.Tk()
root.title("🌦️ Animated Weather Forecast 🌦️")
root.geometry("800x600")
root.resizable(False, False)

# Canvas for background animation
canvas = tk.Canvas(root, width=800, height=150, bg="#87ceeb", highlightthickness=0)
canvas.pack()
clouds = CloudAnimation(canvas, 800, 150)

# Input frame
input_frame = tk.Frame(root, bg="#056db1")
input_frame.place(x=0, y=0, width=800, height=150)

city_label = tk.Label(input_frame, text="Enter City:", font=("Arial", 12, "bold"), bg="#87ceeb")
city_label.pack(side=tk.LEFT, padx=10, pady=50)

city_entry = tk.Entry(input_frame, font=("Arial", 12))
city_entry.pack(side=tk.LEFT, padx=5, pady=50)

search_btn = tk.Button(input_frame, text="Search", font=("Arial", 12, "bold"), bg="#4CAF50", fg="white", command=search_weather)
search_btn.pack(side=tk.LEFT, padx=10, pady=50)

# Scrollable forecast frame
container = tk.Frame(root)
container.pack(fill="both", expand=True)

canvas_frame = tk.Canvas(container)
scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas_frame.yview)
scrollable_frame = tk.Frame(canvas_frame)

scrollable_frame.bind(
    "<Configure>",
    lambda e: canvas_frame.configure(
        scrollregion=canvas_frame.bbox("all")
    )
)

canvas_frame.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas_frame.configure(yscrollcommand=scrollbar.set)

canvas_frame.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

forecast_frame = scrollable_frame

root.mainloop()
