# Video Segmenter

A Python-based toolkit for video segmentation and HLS (HTTP Live Streaming) simulation. This project provides tools for splitting video files into segments, serving them as a live HLS stream, and auditing HLS stream quality.

## Overview

This toolkit consists of three main components:
1. **Video Segmenter** - Splits MP4 videos into 1-second segments for streaming
2. **HLS Stream Server** - Simulates a live HLS stream by serving segments with dynamic playlists
3. **HLS Auditor** - Monitors and validates HLS stream quality in real-time

## Features

- **Precise Video Segmentation**: Split videos into 1-second MP4 fragments with proper keyframes
- **Live HLS Simulation**: Dynamic playlist generation with rolling segment windows
- **Stream Quality Auditing**: Real-time validation of segment availability and timing
- **Low Latency**: Optimized for streaming with minimal delay
- **Fragment MP4**: Segments use fMP4 format suitable for CMAF and DASH

## Prerequisites

- Python 3.7 or later
- FFmpeg (for video segmentation)
- Required Python packages: `requests`

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/stukenov/video-segmenter.git
   cd video-segmenter
   ```

2. Install dependencies:
   ```bash
   pip install requests
   ```

3. Ensure FFmpeg is installed:
   ```bash
   # macOS
   brew install ffmpeg

   # Ubuntu/Debian
   apt-get install ffmpeg

   # Windows
   # Download from https://ffmpeg.org/download.html
   ```

## Usage

### 1. Segment a Video

First, split your input video into 1-second segments:

```bash
python splice.py
```

This will:
- Read `input.mp4`
- Create segments in the `segments/` directory
- Each segment is exactly 1 second with proper keyframes
- Uses fragmented MP4 format (fMP4)

**Customization:**

Edit `splice.py` to change input/output paths:

```python
input_video = "your_video.mp4"
output_folder = "your_segments"
```

### 2. Start the HLS Server

Run the HLS streaming server:

```bash
python hls_stream_server.py
```

The server will:
- Start on `http://localhost:8080`
- Generate dynamic playlists at `/stream.m3u8`
- Randomly select segments from `segments/` directory
- Create new segments every second
- Maintain a 60-second rolling window
- Clean up old segments automatically

**Configuration:**

```python
SEGMENT_SRC_DIR = "segments"  # Source segments directory
WORK_DIR = "work"             # Working directory for live segments
SEGMENT_DURATION = 1          # Segment duration in seconds
PORT = 8080                   # HTTP server port
```

### 3. Monitor Stream Quality (Optional)

In a separate terminal, run the auditor:

```bash
python hls_auditor.py
```

The auditor will:
- Check playlist validity every second
- Validate segment availability
- Verify segment durations (0.5-2.5 seconds range)
- Display real-time statistics

## Architecture

### Video Segmentation Process

```
Input MP4 → FFmpeg → Fragmented MP4 Segments
           ↓
      - GOP = 30 frames
      - Keyframes every 1 second
      - Fragmented MP4 format
      - AAC audio encoding
```

FFmpeg command breakdown:
- `-g 30`: GOP size (keyframe interval)
- `-force_key_frames`: Ensures keyframes at exact intervals
- `-movflags frag_keyframe+empty_moov`: Creates fragmented MP4
- `-segment_time 1`: 1-second segments

### HLS Server Architecture

```
Scheduler Thread              HTTP Server Thread
      ↓                              ↓
Pick random segment          Serve playlist/segments
      ↓                              ↓
Copy to work dir            Handle GET requests
      ↓                              ↓
Update playlist             Return m3u8/mp4
      ↓
Clean old segments
```

### HLS Playlist Format

```m3u8
#EXTM3U
#EXT-X-VERSION:7
#EXT-X-TARGETDURATION:2
#EXT-X-MEDIA-SEQUENCE:1715364211
#EXTINF:1.000,
1715364211.mp4
#EXTINF:1.000,
1715364212.mp4
```

## Use Cases

- **Live Streaming Simulation**: Test HLS players without actual live sources
- **Development Testing**: Develop and debug HLS applications locally
- **Quality Assurance**: Validate HLS implementation compliance
- **Load Testing**: Test CDN and player behavior with predictable streams
- **Educational**: Learn HLS protocol and video streaming concepts

## Playing the Stream

Use any HLS-compatible player:

### VLC Media Player
```
File → Open Network Stream → http://localhost:8080/stream.m3u8
```

### FFplay
```bash
ffplay http://localhost:8080/stream.m3u8
```

### Safari Browser
```
Open: http://localhost:8080/stream.m3u8
```

### Video.js (HTML5)
```html
<video id="player" controls></video>
<script src="https://vjs.zencdn.net/7.20.3/video.min.js"></script>
<script>
  videojs('player', {
    sources: [{
      src: 'http://localhost:8080/stream.m3u8',
      type: 'application/x-mpegURL'
    }]
  });
</script>
```

## Advanced Configuration

### Custom Segment Duration

To change segment duration, modify both `splice.py` and `hls_stream_server.py`:

```python
# splice.py
"-segment_time", "2",  # 2-second segments

# hls_stream_server.py
SEGMENT_DURATION = 2
```

### Longer Rolling Window

Increase the retention time in `hls_stream_server.py`:

```python
threshold = now - 120  # Keep segments for 2 minutes
```

### Audio-Only Streaming

Modify `splice.py` to exclude video:

```python
"-vn",              # No video
"-c:a", "aac",      # AAC audio codec
```

## Performance Considerations

- **Segment Size**: 1-second segments = ~100-500KB each (depends on bitrate)
- **Memory Usage**: Server keeps 60 segments in memory (~6-30MB)
- **CPU Usage**: Minimal (no transcoding during streaming)
- **Disk I/O**: One random read per second from source segments

## Troubleshooting

### Segments Not Playing

Check that segments have proper keyframes:

```bash
ffprobe segments/segment_000.mp4 -show_frames | grep key_frame
```

### Playlist Not Updating

Ensure write permissions on `work/` directory:

```bash
chmod 755 work/
```

### Port Already in Use

Change the port in `hls_stream_server.py`:

```python
PORT = 8888  # Use different port
```

## File Structure

```
video-segmenter/
├── splice.py              # Video segmentation tool
├── hls_stream_server.py   # HLS streaming server
├── hls_auditor.py         # Stream quality auditor
├── segments/              # Source segments (created by splice.py)
├── work/                  # Live segments and playlist (created by server)
└── stream.m3u8           # HLS playlist (in work/)
```

## Technical Details

### Fragmented MP4 Format

Segments use fMP4 format with:
- `frag_keyframe`: Each segment starts with a keyframe
- `empty_moov`: Movie box at the beginning (before mdat)
- `default_base_moof`: Simplified fragment structure

This format is compatible with:
- HLS (Apple HTTP Live Streaming)
- CMAF (Common Media Application Format)
- DASH (Dynamic Adaptive Streaming over HTTP)

### Stream Continuity

The server ensures stream continuity by:
1. Using UNIX timestamps as segment filenames
2. Maintaining sequential media sequence numbers
3. Atomic file operations (write to .tmp, then rename)
4. Rolling window cleanup without gaps

## License

MIT License - see LICENSE file for details.

Copyright (c) 2025 Saken Tukenov

## Contributing

Contributions are welcome! Feel free to submit issues or pull requests.

## Future Enhancements

- [ ] Adaptive bitrate streaming (multiple quality levels)
- [ ] Server-side ad insertion (SSAI)
- [ ] DVR functionality (segment recording)
- [ ] WebSocket for real-time monitoring
- [ ] Docker containerization
- [ ] Multi-channel support
