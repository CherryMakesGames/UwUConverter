from pathlib import Path

import av

from media_formats import AUDIO_ENCODERS, MUXERS


def available_encoders(names):
    for name in names:
        try:
            av.codec.Codec(name, "w")
        except ValueError:
            continue
        yield name


def choose_encoder(names):
    encoder = next(available_encoders(names), None)
    if encoder is None:
        raise RuntimeError("No compatible encoder installed. Tried " + ", ".join(names))
    return encoder


def add_audio_stream(output_file, incoming, encoder, bitrate=None, sample_rate=None, channels=None):
    rate = sample_rate or incoming.codec_context.sample_rate or 48000
    rates = av.codec.Codec(encoder, "w").audio_rates
    if rates and rate not in rates:
        if sample_rate:
            raise ValueError(f"{encoder} supports sample rates {sorted(rates)}")
        rate = min(rates, key=lambda value: abs(value - rate))

    if encoder == "vorbis" and channels == 1:
        raise ValueError("The native Vorbis encoder requires stereo. For mono OGG use --audio-codec libopus.")
    stream = output_file.add_stream(encoder, rate=rate)
    incoming.codec_context.thread_count = 1
    stream.codec_context.thread_count = 1
    if channels:
        stream.layout = "mono" if channels == 1 else "stereo"
    if encoder in ("vorbis", "opus"):
        stream.codec_context.options = {"strict": "-2"}
    if bitrate:
        stream.bit_rate = bitrate
    return stream


def convert_audio(file_path, output_file_path, output_format, *, audio_codec=None,
                  audio_bitrate=None, sample_rate=None, channels=None):
    fmt = output_format.lower()
    if fmt not in AUDIO_ENCODERS:
        raise ValueError("Unsupported audio output format: " + fmt)
    if Path(file_path).resolve() == Path(output_file_path).resolve():
        raise ValueError("Input and output paths must differ")

    encoder = audio_codec or choose_encoder(AUDIO_ENCODERS[fmt])
    defaults = {"libmp3lame": 320000, "vorbis": 192000, "libopus": 192000,
                "wmav1": 192000, "wmav2": 192000}
    with av.open(str(file_path)) as source:
        if not source.streams.audio:
            raise ValueError("The input file contains no audio stream")
        incoming = source.streams.audio[0]
        with av.open(str(output_file_path), "w", format=MUXERS.get(fmt, fmt)) as output:
            stream = add_audio_stream(output, incoming, encoder,
                                      audio_bitrate or defaults.get(encoder),
                                      sample_rate, channels)
            for frame in source.decode(incoming):
                for packet in stream.encode(frame):
                    output.mux(packet)
            for packet in stream.encode():
                output.mux(packet)
