"""Container-safe PyAV conversion with automatic compatible codec fallback."""
from pathlib import Path
import av

from settings import get_bool
from conversion_pool import configure_encoder
from media_formats import VIDEO_ENCODERS, MUXERS
from audio_converter import add_audio_stream

# Codec identifiers returned by AV streams may have aliases; only copy known
# container-safe pairs, otherwise transcode to a supported target pair.
COPYABLE = {
    "mp4": ({"h264", "hevc", "mpeg4", "av1"}, {"aac", "mp3", "alac"}),
    "mov": ({"h264", "hevc", "mpeg4", "prores", "av1"}, {"aac", "mp3", "alac", "pcm_s16le"}),
    "mkv": (None, None),  # Matroska accepts many codecs; muxer can still reject some.
    "webm": ({"vp8", "vp9", "av1"}, {"vorbis", "opus"}),
    "avi": ({"mpeg4", "mpeg2video", "mjpeg"}, {"mp3", "pcm_s16le"}),
    "ts": ({"h264", "hevc", "mpeg2video"}, {"aac", "ac3", "mp2"}),
    "flv": ({"h264", "flv1"}, {"aac", "mp3"}),
}


def _encoder_available(name):
    try:
        av.codec.Codec(name, "w")
        return True
    except Exception:
        return False


def choose_encoder(candidates):
    for encoder in candidates:
        if _encoder_available(encoder):
            return encoder
    raise RuntimeError("No compatible encoder available for this output container: " + ", ".join(candidates))


def needs_transcoding(input_file, output_format):
    if output_format not in COPYABLE:
        raise ValueError("Unsupported video output format: " + output_format)
    video_allowed, audio_allowed = COPYABLE[output_format]
    for stream in input_file.streams:
        if stream.type not in ("video", "audio"):
            continue
        if video_allowed is not None and stream.type == "video" and stream.codec_context.name.lower() not in video_allowed:
            return True
        if audio_allowed is not None and stream.type == "audio" and stream.codec_context.name.lower() not in audio_allowed:
            return True
    return False


def convert_video(file_path, output_file_path, output_format, **options):
    output_format = output_format.lower()
    if output_format not in VIDEO_ENCODERS:
        raise ValueError("Unsupported video output format: " + output_format)

    source = Path(file_path)
    destination = Path(output_file_path)

    if source.resolve() == destination.resolve():
        raise ValueError("Input and output paths must differ")

    allow_fallback = get_bool(
        "Operations",
        "codec_fallback",
        True,
    )
    container_format = MUXERS.get(output_format, output_format)

    # Inspect streams and perform the normal conversion using the same open
    # input container.  The old path opened every source once for probing and
    # then again for the actual work (and a third time before transcoding).
    # Avoiding those extra opens is particularly noticeable in large batches
    # and on network/removable storage.
    with av.open(str(source)) as input_file:
        must_transcode = needs_transcoding(
            input_file,
            output_format,
        )

        if must_transcode or options:
            if not options and not allow_fallback:
                raise RuntimeError(
                    "The input uses codecs that are not supported by "
                    + output_format.upper()
                    + ". Enable automatic codec fallback in Settings "
                    + "or choose another output container."
                )

            _transcode_input(
                input_file,
                destination,
                output_format,
                container_format,
                **options,
            )
            return

        try:
            with av.open(
                str(destination),
                "w",
                format=container_format,
            ) as output_file:
                remux(
                    input_file,
                    output_file,
                )

            return

        except (
            av.AVError
            if hasattr(av, "AVError")
            else Exception,
            ValueError,
            OSError,
        ) as error:
            # Even a known codec may be rejected by the actual muxer.  At
            # this point the input may have been partially consumed, so only
            # this uncommon fallback case needs to reopen it.
            destination.unlink(missing_ok=True)

            if not allow_fallback:
                raise RuntimeError(
                    "The selected container rejected the source codecs. "
                    "Enable automatic codec fallback in Settings "
                    "to transcode them to a compatible format."
                ) from error

    with av.open(str(source)) as input_file:
        _transcode_input(
            input_file,
            destination,
            output_format,
            container_format,
        )


def _transcode_input(
    input_file,
    destination,
    output_format,
    container_format,
    video_codec=None, audio_codec=None, video_bitrate=None, audio_bitrate=None,
    sample_rate=None, channels=None, no_audio=False,
):
    has_video = any(
        stream.type == "video"
        for stream in input_file.streams
    )
    has_audio = any(
        stream.type == "audio"
        for stream in input_file.streams
    )

    if not has_video and (video_codec or video_bitrate or no_audio):
        raise ValueError("The input file contains no video stream")
    if not has_audio and (audio_codec or audio_bitrate or sample_rate or channels):
        raise ValueError("The input file contains no audio stream")

    video_names, audio_names = VIDEO_ENCODERS[output_format]
    video_encoder = (video_codec or choose_encoder(video_names)) if has_video else None
    audio_encoder = None
    if has_audio and not no_audio:
        audio_encoder = audio_codec or choose_encoder(audio_names)

    with av.open(
        str(destination),
        "w",
        format=container_format,
    ) as output_file:
        transcode(
            input_file,
            output_file,
            video_encoder,
            audio_encoder,
            video_bitrate, audio_bitrate, sample_rate, channels,
        )


def remux(input_file, output_file):
    stream_map = {}
    for stream in input_file.streams:
        if stream.type in ("video", "audio"):
            stream_map[stream.index] = output_file.add_stream_from_template(stream)
    for packet in input_file.demux():
        if packet.dts is None or packet.stream.index not in stream_map:
            continue
        packet.stream = stream_map[packet.stream.index]
        output_file.mux(packet)


def transcode(input_file, output_file, video_encoder, audio_encoder,
              video_bitrate=None, audio_bitrate=None, sample_rate=None, channels=None):
    stream_map = {}
    for incoming in input_file.streams:
        if incoming.type == "video" and video_encoder:
            incoming.codec_context.thread_count = 1
            outgoing = output_file.add_stream(video_encoder, rate=incoming.average_rate or 30)
            configure_encoder(outgoing)
            outgoing.width = incoming.codec_context.width
            outgoing.height = incoming.codec_context.height
            outgoing.pix_fmt = "yuvj420p" if video_encoder == "mjpeg" else "yuv420p"
            if video_bitrate:
                outgoing.bit_rate = video_bitrate
            stream_map[incoming.index] = outgoing
        elif incoming.type == "audio" and audio_encoder:
            outgoing = add_audio_stream(output_file, incoming, audio_encoder,
                                        audio_bitrate, sample_rate, channels)
            stream_map[incoming.index] = outgoing
    if not stream_map:
        raise ValueError("No video or audio streams to convert")
    for packet in input_file.demux():
        outgoing = stream_map.get(packet.stream.index)
        if outgoing is None:
            continue
        for frame in packet.decode():
            for encoded in outgoing.encode(frame):
                output_file.mux(encoded)
    for outgoing in stream_map.values():
        for encoded in outgoing.encode():
            output_file.mux(encoded)
