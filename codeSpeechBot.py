import speech_recognition as sr
import openai
import pyttsx3
import tkinter as tk
from tkinter import scrolledtext, simpledialog, ttk
import threading
import requests
from googletrans import Translator

# OpenAI API Key (Replace with your actual API key)
openai.api_key = "OPENAI_API_KEY"

# Initialize recognizer, TTS engine, and translator
recognizer = sr.Recognizer()
engine = pyttsx3.init()
translator = Translator()

# Flag for controlling speech synthesis
is_speaking = False
speech_event = threading.Event()  # Event to control speech stopping

# Function to process user input
def process_input(user_input):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": user_input}]
        )
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error: {e}"

# Speech recognition function
def get_speech_input_and_process():
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)
        chat_display.insert(tk.END, "🎙 Listening...\n", "ai")
        try:
            audio = recognizer.listen(source, timeout=10)
            text = recognizer.recognize_google(audio)
            display_response(text)
        except sr.UnknownValueError:
            chat_display.insert(tk.END, "❌ AI: Could not understand. Try again.\n", "ai")
        except sr.RequestError:
            chat_display.insert(tk.END, "❌ AI: Speech recognition error.\n", "ai")
        except Exception as e:
            chat_display.insert(tk.END, f"❌ AI: Error - {str(e)}\n", "ai")

# Function to handle responses
def display_response(user_input):
    chat_display.insert(tk.END, f"🗣 You: {user_input}\n", "user")
    ai_response = process_input(user_input)
    chat_display.insert(tk.END, f"🤖 AI: {ai_response}\n", "ai")
    threading.Thread(target=speak_text, args=(ai_response,)).start()
    text_entry.delete(0, tk.END)

# Text-to-speech
def speak_text(text):
    global is_speaking
    if not is_speaking:
        is_speaking = True
        speech_event.clear()  # Clear the event to allow speaking
        engine.say(text)
        engine.runAndWait()
        is_speaking = False

# Stop Speaking
def stop_speaking():
    global is_speaking
    if is_speaking:
        speech_event.set()  # Set the event to stop speech immediately
        engine.stop()  # Immediately stop speaking
        is_speaking = False
        chat_display.insert(tk.END, "⏹ AI: Stopped speaking.\n", "ai")

# Handle text input
def handle_text_input(event=None):
    user_input = text_entry.get()
    if user_input.strip():
        display_response(user_input)

# Clear chat
def clear_chat():
    chat_display.delete(1.0, tk.END)

# Get weather based on selected city
def get_weather():
    selected_city = city_combobox.get()
    if selected_city:
        api_key = "weather_API_KEY"
        url = f"http://api.openweathermap.org/data/2.5/weather?q={selected_city}&appid={api_key}&units=metric"
        response = requests.get(url).json()
        if response["cod"] == 200:
            weather_info = f"🌡 {selected_city}: {response['main']['temp']}°C, {response['weather'][0]['description']}"
            chat_display.insert(tk.END, f"🤖 AI: {weather_info}\n", "ai")
            threading.Thread(target=speak_text, args=(weather_info,)).start()
        else:
            chat_display.insert(tk.END, f"❌ AI: Could not get weather for {selected_city}.\n", "ai")
    else:
        chat_display.insert(tk.END, "⚠ AI: Please select a city.\n", "ai")

# Get global news based on selected city
def get_news():
    selected_city = city_combobox.get()
    if selected_city:
        api_key = "news_API_KEY"
        region_keyword = selected_city if selected_city.lower() != "select city..." else "general"
        url = f"https://newsapi.org/v2/everything?q={region_keyword}&apiKey={api_key}"
        response = requests.get(url).json()
        if response["status"] == "ok":
            headlines = "\n".join([f"🔹 {article['title']}" for article in response["articles"][:5]])
            chat_display.insert(tk.END, f"📰 AI: Top News for {selected_city}:\n{headlines}\n", "ai")
            threading.Thread(target=speak_text, args=(headlines,)).start()
        else:
            chat_display.insert(tk.END, "❌ AI: Could not fetch news.\n", "ai")
    else:
        chat_display.insert(tk.END, "⚠ AI: Please select a city.\n", "ai")

# Translate text based on selected language
def translate_text():
    user_text = simpledialog.askstring("Translate", "Enter text to translate:")
    target_lang = lang_combobox.get()
    if user_text and target_lang:
        try:
            translated = translator.translate(user_text, dest=target_lang).text
            chat_display.insert(tk.END, f"🌍 AI: Translated to {target_lang}: {translated}\n", "ai")
            threading.Thread(target=speak_text, args=(translated,)).start()
        except Exception as e:
            chat_display.insert(tk.END, f"❌ AI: Error during translation: {str(e)}\n", "ai")
    else:
        chat_display.insert(tk.END, "⚠ AI: Please enter text and select a language.\n", "ai")

# Tooltip functions
def show_tooltip(event, text):
    tooltip = tk.Label(root, text=text, background="yellow", font=("Helvetica", 10), padx=5, pady=5)
    tooltip.place(x=event.x_root, y=event.y_root)
    
def hide_tooltip(event):
    for widget in root.winfo_children():
        if isinstance(widget, tk.Label) and widget.cget("background") == "yellow":
            widget.destroy()

# Create text-based buttons with emojis and tooltips
def create_text_button(frame, text, tooltip_text, bg_color, command, row, column):
    button = tk.Button(frame, text=text, command=command, font=("Helvetica", 12, "bold"), bg=bg_color, fg="white", padx=15, pady=10)
    button.grid(row=row, column=column, padx=10, pady=10)

    # Tooltip functionality when hovering over the button
    button.bind("<Enter>", lambda e, tooltip=tooltip_text: show_tooltip(e, tooltip))
    button.bind("<Leave>", hide_tooltip)

# GUI Setup
root = tk.Tk()
root.title("AI Chatbot")
root.geometry("600x750")
root.configure(bg="#F0F4F8")

# Chat display
chat_display = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=60, height=20, font=("Helvetica", 10), bg="#E8F0F9", fg="black", padx=15, pady=15)
chat_display.pack(pady=20, padx=20)
chat_display.tag_config("user", foreground="#4CAF50", font=("Helvetica", 12, "bold"))
chat_display.tag_config("ai", foreground="#1E88E5", font=("Helvetica", 12, "bold"))

# Input field with placeholder and behavior to remove text on focus
def on_focus_in(event, input_type):
    if input_type.get() == input_type.placeholder:
        input_type.delete(0, tk.END)
        input_type.config(fg="black")

def on_focus_out(event, input_type):
    if input_type.get() == "":
        input_type.insert(0, input_type.placeholder)
        input_type.config(fg="grey")

# Input Box for Text Entry
text_entry = tk.Entry(root, width=50, font=("Helvetica", 10), bd=0, bg="#FFFFFF", fg="grey", insertbackground="black")
text_entry.placeholder = "Enter text here..."
text_entry.insert(0, text_entry.placeholder)  # Placeholder text
text_entry.pack(pady=10)
text_entry.bind("<Return>", handle_text_input)
text_entry.bind("<FocusIn>", lambda e: on_focus_in(e, text_entry))
text_entry.bind("<FocusOut>", lambda e: on_focus_out(e, text_entry))

# Input Box for City Selection with placeholder behavior
def city_focus_in(event):
    if city_combobox.get() == "Select city...":
        city_combobox.set("")
        
def city_focus_out(event):
    if city_combobox.get() == "":
        city_combobox.set("Select city...")

# Input Box for Language Selection with placeholder behavior
def lang_focus_in(event):
    if lang_combobox.get() == "Select language...":
        lang_combobox.set("")

def lang_focus_out(event):
    if lang_combobox.get() == "":
        lang_combobox.set("Select language...")

# City and Language ComboBoxes with placeholders
city_combobox = ttk.Combobox(root, values=["New York", "London", "Paris", "Tokyo", "Hyderabad", "Siddipet"], width=30, font=("Helvetica", 10))
city_combobox.set("Select city...")  # Placeholder text
city_combobox.bind("<FocusIn>", city_focus_in)
city_combobox.bind("<FocusOut>", city_focus_out)
city_combobox.pack(pady=5)

lang_combobox = ttk.Combobox(root, values=["en", "es", "fr", "de", "it", "pt", "ru", "zh", "ja"], width=30, font=("Helvetica", 10))
lang_combobox.set("Select language...")  # Placeholder text
lang_combobox.bind("<FocusIn>", lang_focus_in)
lang_combobox.bind("<FocusOut>", lang_focus_out)
lang_combobox.pack(pady=5)

# Buttons for actions, now with 3 buttons in a row
button_frame = tk.Frame(root, bg="#F0F4F8")
button_frame.pack(pady=10)

create_text_button(button_frame, "🎤 Speak", "Click to speak", "#4CAF50", get_speech_input_and_process, 0, 0)
create_text_button(button_frame, "⏹ Stop Speaking", "Click to stop AI's speech", "#F44336", stop_speaking, 0, 1)
create_text_button(button_frame, "🌤 Weather", "Get weather information", "#FF9800", get_weather, 0, 2)
create_text_button(button_frame, "📰 News", "Get top news headlines", "#2196F3", get_news, 1, 0)
create_text_button(button_frame, "🌍 Translate", "Translate text", "#9C27B0", translate_text, 1, 1)
create_text_button(button_frame, "🧹 Clear", "Clear chat", "#607D8B", clear_chat, 1, 2)

# Start the Tkinter loop
root.mainloop()
