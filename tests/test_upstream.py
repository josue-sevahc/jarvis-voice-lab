def test_actual_openjarvis_contract_wav_and_mp3():
    from voice_lab.openjarvis_compat import VoiceLabTTSBackend
    from voice_lab.upstream.tts import TTSBackend,TTSResult
    from voice_lab.runtime import runtime
    b=VoiceLabTTSBackend('espeak')
    try:
        assert isinstance(b,TTSBackend) and b.health() and b.available_voices()==['pt-br']
        wav=b.synthesize('Às suas ordens, senhor.',output_format='wav')
        assert isinstance(wav,TTSResult) and wav.audio[:4]==b'RIFF' and wav.format=='wav'
        mp3=b.synthesize('Todos os sistemas estão operacionais.')
        assert mp3.format=='mp3' and mp3.audio[:3]==b'ID3'
    finally:runtime.unload()
