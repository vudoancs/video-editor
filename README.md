# Tạo Facebook Reels và Instagram Post

Yêu cầu: Python 3.9+, FFmpeg (có libx264) và ffprobe trong PATH. Không cần cài thư viện pip.

## 1. Cài FFmpeg

macOS: `brew install ffmpeg`

Ubuntu/Debian: `sudo apt install ffmpeg`

Windows: cài FFmpeg, thêm thư mục bin vào PATH; dùng `py` thay `python3` nếu cần.

## 2. Thêm input

Đặt cạnh make_videos.py ba thư mục:

```
images/
  bg.png
  end-facebook.png
  end-instagram.png
  001.png
  002.png
  003.jpg
  004.jpg
audios/
  001_intro.mp3
  002_travel.mp3
assets/
  outro.mp3
```

Ảnh nội dung phải có tên chỉ gồm số (không tính đuôi file). Hỗ trợ PNG/JPG/JPEG/WebP/BMP. Audio có tên bắt đầu bằng số, hỗ trợ MP3/WAV/M4A/AAC/FLAC/OGG/Opus. Không đọc thư mục con.

Audio xếp theo giá trị số tăng dần, không theo thứ tự chữ. Mỗi audio ghép với cặp ảnh lẻ–chẵn tăng dần: audio đầu tiên + ảnh 001 Facebook + ảnh 002 Instagram; audio thứ hai + ảnh 003 Facebook + ảnh 004 Instagram. Nếu bắt đầu từ ảnh 005/006 cũng được. Cặp lẻ n bắt buộc có ảnh chẵn n+1. Số đầu tên audio không cần trùng số tên ảnh. Không chấp nhận trùng giá trị số, kể cả 1.png và 001.jpg. Yêu cầu đúng 2 ảnh nội dung cho mỗi audio.

Asset bắt buộc (không tính vào danh sách ảnh đánh số):

- `images/bg.png`: background Instagram.
- `images/end-facebook.png`: thẻ kết thúc Facebook, nên 1080×1920.
- `images/end-instagram.png`: thẻ kết thúc Instagram, nên 1080×1080.
- `assets/outro.mp3`: giọng đọc kết thúc dùng chung (khoảng 2 giây, “Follow for more IELTS Speaking practice.”), tối đa 4 giây.

Thẻ kết thúc đã có sẵn chữ; script không chèn thêm chữ. Thẻ kết thúc hiển thị toàn khung (thay hẳn ảnh nội dung, không nằm trong hộp Instagram), giữ tỷ lệ, không crop, không méo; vùng dư màu đen. Ví dụ ảnh 1080×1350 trên khung Instagram 1080×1080 sẽ có hai dải đen hai bên.

Script kiểm tra đủ asset kết thúc và độ dài outro trước khi xuất bất kỳ video nào. Thiếu file hoặc outro dài hơn 4 giây sẽ báo lỗi rõ ràng và dừng (không tự cắt outro).

## 3. Kiểm tra và chạy

```
python3 make_videos.py --check
python3 make_videos.py
```

Không cần config. Mặc định đọc images/, audios/ và assets/ cạnh script, kể cả khi terminal đang ở thư mục khác.

`--check` in thời lượng outro, và với mỗi video: thời lượng audio, thời điểm chuyển sang thẻ kết thúc và tổng thời lượng.

Video nằm tại:

```
output/facebook/001_facebook.mp4
output/instagram/001_instagram.mp4
output/facebook/002_facebook.mp4
output/instagram/002_instagram.mp4
```

Tên output dùng số đầu tên audio. File đã có tự bỏ qua. Muốn xuất lại: `python3 make_videos.py --overwrite`.

## Dòng thời gian

D = thời lượng audio chính.

| Thời gian | Hình | Âm thanh |
|---|---|---|
| 0 → 2s | Ảnh nội dung | Im lặng |
| 2s → D+2 | Ảnh nội dung | Toàn bộ audio chính |
| D+2 → D+4 | Ảnh nội dung | Nghỉ 2 giây (im lặng) |
| D+4 → D+8 | Thẻ kết thúc của nền tảng | outro.mp3 phát một lần ngay khi thẻ xuất hiện, sau đó im lặng |

Tổng thời lượng: D + 8 giây. Ví dụ audio 30 giây → video 38 giây.

Thời điểm chuyển cảnh được làm tròn lên frame kế tiếp ở 30 FPS (khoảng nghỉ có thể dài hơn 2 giây tối đa 1 frame ≈ 0,033s), không bao giờ cắt lời ở cuối audio chính. Thẻ kết thúc luôn kéo dài đúng 4 giây (120 frame). Outro không bị kéo giãn, lặp lại hay trộn đè lên audio chính. Thời lượng audio được đo bằng cách giải mã thật, không dựa vào metadata.

## Hình ảnh và âm thanh

- Facebook: 1080×1920, 30 FPS; ảnh giữ tỷ lệ, vừa trong khung, vùng dư màu đen.
- Instagram: 1080×1080, 30 FPS; bg.png phủ kín khung, crop phần dư nhưng giữ tỷ lệ. Ảnh nội dung nằm chính giữa trong hộp 960×960, giữ tỷ lệ và không crop. Hộp này chừa lề tối thiểu 60 px để thấy background.
- PNG trong suốt giữ alpha khi ghép. Nền trắng có sẵn trong JPG/PNG vẫn che background. Vùng trong suốt của thẻ kết thúc hiện màu đen.
- MP4 H.264 yuv420p, AAC stereo 192 kbps, 48 kHz, faststart. Mọi audio được chuẩn hóa timestamp, 48 kHz, stereo trước khi nối.
- Upscale ảnh nhỏ không tạo thêm chi tiết thật.

Đổi hộp ảnh Instagram, ví dụ phủ hết khung (background chỉ lộ ở vùng trống hoặc trong suốt):

```
python3 make_videos.py --ig-width 1080 --ig-height 1080
```

Đọc folder khác (đường dẫn tùy chọn tương đối tính từ terminal):

```
python3 make_videos.py --images "/path/to/images" --audios "/path/to/audios" --assets "/path/to/assets" --output "/path/to/output"
```

`--assets` chỉ định thư mục chứa outro.mp3 (mặc định assets/ cạnh script). Ảnh end-facebook.png và end-instagram.png luôn nằm trong thư mục `--images`.

Xuất nhanh hơn: `python3 make_videos.py --preset veryfast`

Giảm dung lượng: `python3 make_videos.py --crf 23`

Script chạy tuần tự, in kế hoạch ghép file trước khi xuất. Encode lỗi sẽ tiếp tục clip còn lại và trả exit code 1. File lỗi được dọn, file output cũ được giữ cho đến khi xuất mới thành công. Ctrl+C dừng và có thể chạy lại. Không chạy hai tiến trình vào cùng output. Khi thay input, asset kết thúc hoặc thông số, dùng --overwrite hoặc output mới (video cũ không có thẻ kết thúc sẽ bị bỏ qua nếu không có --overwrite). --check giải mã audio để đo thời lượng nhưng không giải mã toàn bộ ảnh; mở clip đầu ra trước khi đăng.
