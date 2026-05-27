# 3D Maha Meru Visualizer - Demo Setup Instructions

This document explains how to run the interactive 3D visualizer for the Sri Devi Khadgamala Stotram locally.

## Minimal Files Needed
To share the demo with friends, distribute only the following files (maintaining this exact structure):

```text
├── index.html
├── styles.css
├── stotram_data.js
├── mahameru.js
├── app.js
├── DEMO_INSTRUCTIONS.md
└── corpus/
    └── Sri-Devi-Khadgamala-Stotram.mp3  <-- (To be downloaded by user)
```

> [!NOTE]
> All core libraries (like Three.js and OrbitControls) are loaded automatically via secure CDNs directly in the browser, and the visual assets/starfields are procedurally generated in code. No external libraries or image files are required.

---

## Step 1: Download the Audio File
Because the audio file is large, it is not packaged directly. 

1. Create a folder named `corpus` in the same directory as `index.html`.
2. Download the MP3 file from the following source:
   * **URL**: [Download Sri-Devi-Khadgamala-Stotram.mp3](http://ambajimandir.com/wp-content/uploads/2023/06/Sri-Devi-Khadgamala-Stotram.mp3)
3. Save the file inside the `corpus/` folder and name it exactly:
   `Sri-Devi-Khadgamala-Stotram.mp3`

---

## Step 2: Run a Local HTTP Server
Modern web browsers restrict advanced Web Audio and 3D WebGL features when loaded directly from the local hard drive (using the `file://` protocol) due to Cross-Origin Resource Sharing (CORS) security features. 

To run the demo, launch a simple HTTP server in the root folder where `index.html` is located.

### Option A: Using Python (Recommended)
Python is pre-installed on most systems. Open your terminal or command prompt, navigate to the extracted folder, and run:
```bash
python -m http.server 8080
```

### Option B: Using Node.js / NPM
If you have Node.js installed, run:
```bash
npx http-server -p 8080
```

---

## Step 3: Open in Browser
Once the server is running, open your web browser and navigate to:
[http://localhost:8080](http://localhost:8080)

Press **"Begin Sadhana"** to start the audio playback, rotation, and audio spectrum visualization synchronized with the 3D Maha Meru geometry.
