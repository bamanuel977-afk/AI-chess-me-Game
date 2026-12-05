# AI Chess me 3D website Game

An interactive 3D Gothic Cathedral chess game built with **Three.js** and a **Python (Flask)** backend. Command sculpted stone pieces across an obsidian altar with cinematic melee captures, stone shatter physics, and dramatic checkmate sequences.

## Highlights

- **Human vs Human (Both Sides):** Play both White and Black locally on the same board (default mode), with an optional **Auto-Flip Cam** that rotates smoothly to the next player's side after each move.
- **Human vs AI:** Switch directly from the top navigation bar at any time to play White or Black against the Python tactical AI, or trigger a one-click **AI Move** assist.
- **3D Cathedral & Physics:** Real-time WebGL2 cathedral lighting, flickering fire braziers, melee capture animations, stone shatter debris, and a checkmate king-fall sequence.
- **Top Menu Bar HUD:** Clean top navigation with **Play Mode**, **Game Actions**, **Camera Views** (`Player Cam`, `Overhead`, `Side`, `Cathedral`), and **Display & Gestures**, plus a responsive mobile menu sheet.
- **Python Backend:** Server-side chess rules (castling, promotion, check/checkmate), tactical AI, cached 3D `.glb` asset decoding, and multiplayer room sync via Server-Sent Events (SSE).

## Quick Start

Requires **Python 3.10+** and a modern browser with WebGL2 enabled (Chrome, Edge, or Firefox).

pip install -r requirements.txt
python app.py
