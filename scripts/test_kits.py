"""Exercise the distributed files after check.py. Requires FFmpeg and ffprobe."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def media(path):
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    video,audio=probe['streams']
    assert video['codec_name']=='h264' and video['nb_frames']=='240'
    assert video['r_frame_rate']=='16/1' and float(video['duration'])==15
    assert audio['channels']==2 and audio['codec_name']=='aac' and abs(float(audio['duration'])-15)<.04
    return (video['width'],video['height'])


def test():
    projects=sorted(Path('dist').glob('*/*.zip'))
    assert len(projects)==4
    for archive in projects:
        with tempfile.TemporaryDirectory() as folder, ZipFile(archive) as z:
            z.extractall(folder)
            output=Path(folder,'my-cut.mp4')
            subprocess.run([sys.executable,'rebuild.py'],cwd=folder,check=True)
            original=archive.parent/'film.mp4'
            assert media(output)==media(original)
            identical=sha256(original.read_bytes()).digest()==sha256(output.read_bytes()).digest()
            for name in ['1','2','3','ambience','cue']:
                for stage in (['motion','frame'] if name.isdigit() else ['motion']):
                    graph=json.loads(subprocess.check_output([sys.executable,'render_shot.py',name,
                              '--stage',stage,'--dry-run','--seed','2211'],cwd=folder))
                    assert any(n['inputs'].get('seed',n['inputs'].get('noise_seed'))==2211 for n in graph.values())
            print(archive.stem,'240 frames, 15s stereo, 8 graphs. Byte-identical on this FFmpeg build:',identical)
            if archive.stem=='forest-delivery':
                subprocess.run([sys.executable,'rebuild.py','--replace','2','03.mp4',
                                '--no-effects','--music','score.flac','--out','alt.mp4'],cwd=folder,check=True)
                assert media(Path(folder,'alt.mp4'))==media(original)


if __name__=='__main__':
    test()
