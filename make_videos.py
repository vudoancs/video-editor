#!/usr/bin/env python3
"""Batch Facebook Reels + Instagram posts. Python 3.9+, FFmpeg/ffprobe."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.mp4'}
AUDIO_EXTS = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg', '.opus'}
SPECIAL_IMAGES = {'bg.png', 'end-facebook.png', 'end-instagram.png'}
FPS = 30
RATE = 48000
FRAME_SAMPLES = RATE // FPS   # 1600 mẫu audio cho mỗi frame video
INTRO_SECONDS = 1             # im lặng trước audio chính
GAP_SECONDS = 2               # nghỉ sau audio chính, trước thẻ kết thúc + outro
ENDING_SECONDS = 4            # thời lượng thẻ kết thúc
ENDING_FRAMES = ENDING_SECONDS * FPS
ENDING_SAMPLES = ENDING_SECONDS * RATE


def numbered_files(folder, extensions, audio=False):
    if not folder.is_dir():
        raise ValueError(f'Không tìm thấy thư mục: {folder}')
    result = {}
    pattern = r'^(\d+)' if audio else r'^(\d+)$'
    for path in folder.iterdir():
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        match = re.match(pattern, path.stem)
        if not match:
            if not audio and path.name in SPECIAL_IMAGES:
                continue
            print(f'Bỏ qua tên không đúng định dạng: {path.name}')
            continue
        number = int(match[1])
        if number <= 0:
            raise ValueError(f'Số thứ tự phải lớn hơn 0: {path}')
        if number in result:
            raise ValueError(f'Trùng số thứ tự {number}: {result[number].name}, {path.name}')
        result[number] = path.resolve()
    return dict(sorted(result.items()))


def audio_samples(path):
    """Số mẫu 48 kHz sau khi giải mã thật (chính xác hơn metadata, nhất là MP3 VBR)."""
    data = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'json', str(path)
    ], text=True)
    if not any(s.get('codec_type') == 'audio' for s in json.loads(data).get('streams', [])):
        raise ValueError(f'File không có audio: {path}')
    process = subprocess.Popen([
        'ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-map', '0:a:0',
        '-af', 'asetpts=PTS-STARTPTS', '-ac', '1', '-ar', str(RATE), '-f', 's16le', '-'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    size = 0
    while True:
        chunk = process.stdout.read(1 << 20)
        if not chunk:
            break
        size += len(chunk)
    error = process.stderr.read().decode(errors='replace').strip()
    if process.wait() != 0:
        raise ValueError(f'Không giải mã được audio {path}: {error}')
    samples = size // 2
    if samples <= 0:
        raise ValueError(f'Thời lượng audio không hợp lệ: {path}')
    return samples


def image_size(path):
    data = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height', '-of', 'json', str(path)
    ], text=True)
    streams = json.loads(data).get('streams', [])
    if not streams or not streams[0].get('width') or not streams[0].get('height'):
        raise ValueError(f'Không đọc được ảnh: {path}')
    return streams[0]['width'], streams[0]['height']


def ending_assets(args):
    """Kiểm tra toàn bộ asset kết thúc trước khi xuất video nào."""
    missing = []
    ends = {}
    for platform in ['facebook', 'instagram']:
        path = (args.images / f'end-{platform}.png').resolve()
        if path.is_file():
            ends[platform] = path
        else:
            missing.append(f'ảnh kết thúc {path}')
    outro = (args.assets / 'outro.mp3').resolve()
    if not outro.is_file():
        missing.append(f'audio outro {outro}')
    if missing:
        raise ValueError('Thiếu asset kết thúc: ' + '; '.join(missing))
    for path in ends.values():
        image_size(path)
    samples = audio_samples(outro)
    if samples > ENDING_SAMPLES:
        raise ValueError(f'outro.mp3 dài {samples/RATE:.3f}s, vượt quá thẻ kết thúc '
                         f'{ENDING_SECONDS}s. Hãy rút ngắn outro (script không tự cắt).')
    return ends, outro, samples


def plan(args):
    images = numbered_files(args.images, IMAGE_EXTS)
    audios = numbered_files(args.audios, AUDIO_EXTS, audio=True)
    if not audios:
        raise ValueError('Không tìm thấy audio có tên bắt đầu bằng số.')
    odds = [n for n in images if n % 2 == 1]
    if len(odds) != len(audios) or len(images) != 2 * len(audios):
        raise ValueError(f'Cần đúng {2*len(audios)} ảnh đánh số cho {len(audios)} audio; '
                         f'hiện có {len(images)} ảnh, {len(odds)} ảnh lẻ. '
                         'bg.png, end-facebook.png, end-instagram.png không tính vào số ảnh.')
    for odd in odds:
        if odd + 1 not in images:
            raise ValueError(f'Ảnh số {odd} thiếu ảnh Instagram số {odd+1}.')
    bg = (args.images / 'bg.png').resolve()
    if not bg.is_file():
        raise ValueError(f'Thiếu background Instagram: {bg}')
    ends, outro, outro_samples = ending_assets(args)
    print(f'Outro: {outro.name} ({outro_samples/RATE:.3f}s, thẻ kết thúc {ENDING_SECONDS}s)')
    jobs = []
    for (number, audio), odd in zip(audios.items(), odds):
        samples = audio_samples(audio)
        # Chuyển cảnh ở biên frame đầu tiên sau audio chính + khoảng nghỉ (không cắt lời).
        main_frames = math.ceil(((args.intro + args.gap) * RATE + samples) / FRAME_SAMPLES)
        for platform, image in [('facebook', images[odd]), ('instagram', images[odd+1])]:
            target = (args.output / platform / f'{number:03d}_{platform}.mp4').resolve()
            if target in {audio, image, bg, outro, *ends.values()}:
                raise ValueError('Output không được trùng input.')
            jobs.append(dict(platform=platform, audio=audio, image=image, bg=bg,
                             end=ends[platform], outro=outro, duration=samples / RATE,
                             main_frames=main_frames,
                             transition=main_frames / FPS,
                             total=(main_frames + ENDING_FRAMES) / FPS, target=target))
    return jobs


def render(job, args):
    target = job['target']
    if target.exists() and not args.overwrite:
        print(f'BỎ QUA file đã có: {target}', flush=True)
        return 'skipped'
    instagram = job['platform'] == 'instagram'
    width, height = (1080, 1080) if instagram else (1080, 1920)
    main_frames = job['main_frames']
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
               '-filter_complex_threads', '1']
    if instagram:
        command += ['-loop', '1', '-framerate', str(FPS), '-i', str(job['bg'])]
        base = f'[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,format=rgba[base]'
        box_w, box_h = args.ig_width, args.ig_height
    else:
        command += ['-f', 'lavfi', '-i', f'color=c=black:s={width}x{height}:r={FPS}']
        base = '[0:v]format=rgba[base]'
        box_w, box_h = width, height
    zoom = job.get('zoom', 100) / 100
    box_w, box_h = max(1, round(box_w * zoom)), max(1, round(box_h * zoom))
    dx = round(width * job.get('x', 0) / 100)
    dy = round(height * job.get('y', 0) / 100)
    trim = job.get('trim', '')
    delay = job.get('delay', args.intro * 1000)
    motion = job['image'].suffix.lower() == '.mp4'
    if motion:
        command += ['-stream_loop', '-1']
    else:
        command += ['-loop', '1', '-framerate', str(FPS)]
    visual = f"fps={FPS},trim=start={job.get('offset', 0)},setpts=PTS-STARTPTS," if motion else ''
    command += ['-i', str(job['image']),
                '-loop', '1', '-framerate', str(FPS), '-i', str(job['end']),
                '-i', str(job['audio']), '-i', str(job['outro'])]
    # Chuẩn hóa audio: reset timestamp, 48 kHz, stereo, float trước khi nối.
    norm = (f'asetpts=PTS-STARTPTS,aresample={RATE},'
            f'aformat=sample_fmts=fltp:sample_rates={RATE}:channel_layouts=stereo')
    filters = (
        base + f';[1:v]{visual}scale={box_w}:{box_h}:force_original_aspect_ratio=decrease,'
        f'format=rgba,pad={box_w}:{box_h}:(ow-iw)/2:(oh-ih)/2:color=black@0,setsar=1[fg];'
        f'[base][fg]overlay=(W-w)/2+({dx}):(H-h)/2+({dy}):format=auto,format=yuv420p,'
        f'trim=end_frame={main_frames},setpts=PTS-STARTPTS[main];'
        # Thẻ kết thúc: giữ tỷ lệ, không crop, nền đen (kể cả vùng trong suốt).
        f'color=c=black:s={width}x{height}:r={FPS},format=rgba[endbg];'
        f'[2:v]scale={width}:{height}:force_original_aspect_ratio=decrease,format=rgba,setsar=1[endfg];'
        '[endbg][endfg]overlay=(W-w)/2:(H-h)/2:format=auto,format=yuv420p,'
        f'trim=end_frame={ENDING_FRAMES},setpts=PTS-STARTPTS[end];'
        '[main][end]concat=n=2:v=1:a=0[v];'
        # Đệm im lặng đến đúng frame chuyển cảnh.
        f'[3:a:0]{norm},{trim}adelay={delay}:all=1,apad,'
        f'atrim=end_sample={main_frames*FRAME_SAMPLES},asetpts=PTS-STARTPTS[a1];'
        # Outro phát một lần ngay khi thẻ kết thúc xuất hiện, phần còn lại im lặng.
        f'[4:a:0]{norm},apad,atrim=end_sample={ENDING_SAMPLES},asetpts=PTS-STARTPTS[a2];'
        '[a1][a2]concat=n=2:v=0:a=1[a]'
    )
    command += ['-filter_complex', filters, '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-preset', args.preset,
                '-tune', 'stillimage', '-crf', str(args.crf), '-pix_fmt', 'yuv420p',
                '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', str(RATE),
                '-ac', '2', '-movflags', '+faststart']
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.render-', suffix='.mp4', dir=target.parent)
    os.close(fd)
    try:
        print(f"XUẤT {target.name}: {width}x{height}, {job['total']:.2f}s", flush=True)
        subprocess.run(command + [temporary], check=True)
        os.replace(temporary, target)
        return 'created'
    finally:
        Path(temporary).unlink(missing_ok=True)


def main():
    home = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, default=home/'images')
    parser.add_argument('--audios', type=Path, default=home/'audios')
    parser.add_argument('--assets', type=Path, default=home/'assets', help='Thư mục chứa outro.mp3')
    parser.add_argument('--output', type=Path, default=home/'output')
    parser.add_argument('--ig-width', type=int, default=960, help='Hộp ảnh nội dung Instagram, mặc định 960')
    parser.add_argument('--ig-height', type=int, default=960, help='Hộp ảnh nội dung Instagram, mặc định 960')
    parser.add_argument("--intro", type=int, default=INTRO_SECONDS, choices=range(61), metavar="0..60")
    parser.add_argument("--gap", type=int, default=GAP_SECONDS, choices=range(61), metavar="0..60")
    parser.add_argument('--crf', type=int, default=18, help='0..51; số nhỏ nét hơn, file lớn hơn')
    parser.add_argument('--preset', choices=['ultrafast', 'veryfast', 'fast', 'medium', 'slow'], default='medium')
    parser.add_argument('--check', action='store_true', help='Chỉ kiểm tra và in kế hoạch ghép file')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    try:
        if not 0 <= args.crf <= 51:
            raise ValueError('crf phải trong khoảng 0..51')
        if not (1 <= args.ig_width <= 1080 and 1 <= args.ig_height <= 1080):
            raise ValueError('ig-width và ig-height phải trong khoảng 1..1080')
        for binary in ['ffmpeg', 'ffprobe']:
            if not shutil.which(binary):
                raise ValueError(f'Chưa cài {binary} hoặc chưa thêm vào PATH.')
        jobs = plan(args)
        for job in jobs:
            print(f"{job['audio'].name} + {job['image'].name} -> {job['target']} "
                  f"(audio {job['duration']:.2f}s, kết thúc từ {job['transition']:.3f}s, "
                  f"tổng {job['total']:.3f}s)", flush=True)
        if args.check:
            print(f'Hợp lệ: {len(jobs)} video. Chưa xuất video.')
            return 0
        counts = dict(created=0, skipped=0, failed=0)
        for job in jobs:
            try:
                counts[render(job, args)] += 1
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                counts['failed'] += 1
                print(f"LỖI {job['target']}: {exc}", file=sys.stderr)
        print(f"Hoàn tất: {counts['created']} mới, {counts['skipped']} bỏ qua, {counts['failed']} lỗi.")
        return 1 if counts['failed'] else 0
    except KeyboardInterrupt:
        print('\nĐã dừng. Chạy lại để tiếp tục các video chưa xuất.', file=sys.stderr)
        return 130
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        print(f'LỖI: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
