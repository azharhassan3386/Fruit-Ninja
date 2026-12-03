# Fruit Ninja (Hand-Tracking Game)

A Python version of the classic fruit-slicing game, controlled with your hand through a webcam.
The game tracks your hand with MediaPipe Hand Landmarker and uses it to slice the falling fruit.
Your best score is saved between sessions.

## Demo

A recorded gameplay clip is included: `fruit_ninja_20261001_021114.mp4`.

## Features

- Hand tracking with MediaPipe Hand Landmarker (no mouse or keyboard needed to slice)
- Real-time webcam input and on-screen game graphics
- Persistent high score saved in `highscore.txt`

## Project files

| File | Purpose |
|---|---|
| `fruit_ninja.py` | Main game script |
| `hand_landmarker.task` | MediaPipe hand-tracking model used by the game |
| `highscore.txt` | Stores the best score |
| `fruit_ninja_20261001_021114.mp4` | Gameplay demo video |

## Requirements

- Python 3
- A working webcam
- Python packages: `opencv-python`, `mediapipe`, `numpy`

## Installation

```bash
git clone https://github.com/azharhassan3386/<repository-name>.git
cd <repository-name>
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS
pip install opencv-python mediapipe numpy
```

Keep `hand_landmarker.task` in the same folder as `fruit_ninja.py`.

## Run

```bash
python fruit_ninja.py
```

## How to play

1. Start the game and allow camera access.
2. Stand in front of the camera in good lighting so your hand is clearly visible.
3. Move your hand to slice the fruit as it appears.
4. Try to beat the high score shown in the game.

## Tips

- Use a plain background and good lighting for better hand detection.
- Keep your hand fully inside the camera frame.
- If the camera does not open, close other apps that may be using it.

## Tech stack

Python, OpenCV, MediaPipe

## License

Specify a license (for example MIT) before sharing publicly.

## Author

Azhar Hassan
