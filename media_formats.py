AUDIO_ENCODERS = {
    "mp3": ("libmp3lame", "mp3"),
    "wav": ("pcm_s16le", "pcm_s24le", "pcm_s32le", "pcm_f32le"),
    "flac": ("flac",),
    "ogg": ("libvorbis", "vorbis", "libopus"),
    "opus": ("libopus", "opus"),
    "m4a": ("aac", "alac"),
    "aac": ("aac",),
    "aiff": ("pcm_s16be", "pcm_s24be", "pcm_s32be"),
    "ac3": ("ac3",),
    "wma": ("wmav2", "wmav1"),
    "mp2": ("mp2",),
}

H264 = ("libx264", "h264")
MPEG4 = H264 + ("mpeg4", "libx265", "hevc")
MP3 = AUDIO_ENCODERS["mp3"]
VIDEO_ENCODERS = {
    "mp4": (MPEG4, ("aac", "alac") + MP3),
    "mkv": (MPEG4 + ("libvpx-vp9", "libvpx", "mpeg2video"),
            ("aac", "libopus", "flac", "ac3", "pcm_s16le") + MP3),
    "mov": (MPEG4, ("aac", "alac", "pcm_s16le") + MP3),
    "avi": (("mpeg4", "mjpeg", "mpeg2video"), MP3 + ("pcm_s16le",)),
    "webm": (("libvpx-vp9", "libvpx", "vp9", "vp8"), ("libopus", "libvorbis", "vorbis", "opus")),
    "ts": (H264 + ("mpeg2video", "libx265"), ("aac", "ac3", "mp2")),
    "flv": (H264 + ("flv",), ("aac",) + MP3),
}

MUXERS = {"mkv": "matroska", "ts": "mpegts", "m4a": "ipod",
          "aac": "adts", "wma": "asf"}

VIDEO_OUTPUTS = set(VIDEO_ENCODERS)
AUDIO_OUTPUTS = set(AUDIO_ENCODERS)
VIDEO_INPUTS = {"." + fmt for fmt in VIDEO_OUTPUTS} | {
    ".m4v", ".wmv", ".mpg", ".mpeg", ".m2ts", ".mts", ".3gp", ".vob", ".ogv"
}
AUDIO_INPUTS = {"." + fmt for fmt in AUDIO_OUTPUTS} | {
    ".aif", ".m4b", ".mka", ".oga", ".ape", ".wv", ".caf", ".au"
}
MEDIA_EXTENSIONS = {fmt: "." + fmt for fmt in VIDEO_OUTPUTS | AUDIO_OUTPUTS}
COMPRESSIBLE_VIDEO = {".mp4", ".m4v", ".mov", ".mkv", ".avi", ".webm"}
