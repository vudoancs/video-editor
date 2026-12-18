# Tạo Facebook Reels và Instagram Post

## Tự build Frame trên macOS

Frame mở giao diện trong trình duyệt mặc định. Ứng dụng dùng Python và FFmpeg trên máy Mac mỗi lần chạy. Git chỉ chứa mã nguồn và tài nguyên cần cho việc build. Bạn tạo ZIP trên máy mình.

### 1. Chuẩn bị một lần

Nếu chưa có Homebrew, cài theo [brew.sh](https://brew.sh/) rồi làm theo phần Next steps của trình cài đặt. Mở Terminal và chạy các lệnh sau để cài và kiểm tra công cụ.

```bash
brew install python ffmpeg
python3 --version
ffprobe -version
ffmpeg -hide_banner -encoders | grep ' libx264 '
```

Cần Python 3.9 trở lên và dòng cuối phải hiển thị bộ mã hóa libx264.

### 2. Lấy mã nguồn

Nếu chưa có dự án, chạy hai lệnh sau.

```bash
git clone https://github.com/vudoancs/video-editor.git
cd video-editor
```

Nếu đã có dự án, mở Terminal tại thư mục `video-editor`. Để thử trước khi PR được gộp, chạy `git fetch origin` rồi `git switch work`. Sau khi PR được gộp, dùng `git switch main`. Cập nhật nhánh đã chọn bằng `git pull --ff-only`.

### 3. Build và mở ứng dụng

Trên Mac, nhấp đúp vào `Build Frame.command` trong thư mục dự án hoặc chạy lệnh sau trong Terminal.

```bash
bash "Build Frame.command"
```

Script gọi `python3 build_macos.py`, giải nén ZIP vào thư mục mới `Frame-build.XXXXXX` và mở ứng dụng. Mỗi bản build có thư mục riêng để tránh trộn tệp với bản cũ. Chỉ build trên Mac vì cần osacompile và codesign. Nếu macOS yêu cầu công cụ dòng lệnh, chạy `xcode-select --install` và chờ cài xong.

Nếu gặp lỗi `-1712` khi mở bản cũ, chạy `python3 studio.py --desktop` tại thư mục dự án để mở trực tiếp. Khi dùng bản mới, xem log bằng `tail -n 30 ~/Library/Logs/Frame.log`. Nếu có dòng “Mở”, thử dán URL ở dòng đó vào trình duyệt. Đóng phiên bằng **Thoát Frame** trước khi mở lại.

Giao diện sẽ mở trong trình duyệt. Bạn có thể kéo `Frame.app` vào Applications rồi nhấp đúp để mở lần sau. Bản tự build chưa được ký bằng Developer ID hay công chứng bởi Apple.

### 4. Kiểm tra và cập nhật

- Chọn hai ảnh như `001.png`, `002.png` và một audio như `001_intro.mp3`. Nền, hai ảnh kết thúc và outro đã có trong ứng dụng.
- Nhấn **Kiểm tra**. Khi thấy hai video hợp lệ, nhấn **Xuất tất cả**. Trong Finder, nhấn **⌘⇧G** và nhập `~/Movies/Frame/` để xem kết quả.
- Chọn **Thoát Frame** trước khi đóng tab. Khi có phiên bản mới, chạy `git pull --ff-only` trên nhánh cần dùng và lặp lại bước 3. Nếu đã chép ứng dụng vào Applications, thay bản cũ bằng bản vừa build. Video trong Movies được giữ nguyên.

## Chỉnh từng clip trong Frame

1. Chọn **Nhập tệp** rồi chọn ảnh hoặc MP4 đánh số theo cặp và audio chính. Ví dụ, ghép `001.mp4` và `002.png` với `001.wav`. Nhấn **Kiểm tra** để mở thư viện.
2. Chọn clip bên trái. Kéo trực tiếp hình trong khung hoặc chỉnh **Tỷ lệ**, **Vị trí X** và **Vị trí Y**. Phần vượt khung sẽ bị cắt. Với MP4, chọn giây bắt đầu trong video nguồn. Nên dùng H.264 để trình duyệt xem trước được.
3. Nhấp vào dòng thời gian để tua. Kéo phần giữa sóng âm để đổi thời gian chờ đầu. Kéo hai mép để chọn đoạn audio hoặc nhập **Cắt từ** và **Đến** theo giây trong audio gốc. Khoảng nghỉ cuối là thời gian từ khi hết lời đến thẻ kết thúc.
4. Nhấn **Phát** để nghe thử. **Áp dụng khoảng nghỉ cho cả lô** chỉ sao chép thời gian chờ đầu và nghỉ cuối. **Đặt lại** trong bảng chỉnh sửa khôi phục clip đang chọn.
5. Nhấn **Xuất clip** hoặc **Xuất tất cả**. Tải MP4 ở cuối màn hình. Các chỉnh sửa chỉ lưu trong tab hiện tại và mất khi tải lại trang hoặc nhập lô mới.

Thời lượng clip bằng thời gian chờ đầu + đoạn audio đã chọn + nghỉ cuối (làm tròn lên khung hình) + thẻ kết thúc 4 giây. Video nguồn chạy từ mốc đã chọn, lặp từ đầu nếu thiếu thời lượng và dừng khi hiện thẻ kết thúc. Frame bỏ âm thanh gốc của MP4 và dùng audio riêng cùng outro. Mỗi clip dùng một nguồn hình. Khi xem trước, trình duyệt tải toàn bộ MP4 đang chọn vào bộ nhớ.

## Giao diện web cục bộ

Sau khi cài FFmpeg, chạy `python3 studio.py` trong thư mục dự án và mở [Frame](http://127.0.0.1:8765/) trên cùng máy. Windows dùng `py studio.py`. Dùng một tab và giữ terminal mở đến khi xuất xong.

1. Nhấn **Nhập tệp**. Để trống để dùng tệp trong dự án hoặc chọn toàn bộ nhóm ảnh nội dung và nhóm audio cần thay. Có thể thay riêng từng ảnh nền, ảnh kết thúc và outro trong mục mở rộng. Tệp chọn từ trình duyệt chỉ dùng tạm cho lần xuất hiện tại.
2. Chỉnh thời gian, kích thước ảnh Instagram, chất lượng và tốc độ. Nhấn **Kiểm tra** để xem từng cặp ảnh và audio cùng thời lượng dự kiến.
3. Nhấn **Xuất tất cả**. Tải từng MP4 hoặc lấy cả bộ trong `output/<mã phiên>/`. Các lần xuất trước được giữ lại. Nhấn Ctrl+C ở terminal để tắt máy chủ.

Dòng thời gian bên dưới dùng giá trị mặc định. Khi chạy bằng dòng lệnh, dùng `--intro 1 --gap 2` để đặt khoảng lặng trước và sau audio (số giây nguyên từ 0 đến 60).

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

Ảnh nội dung phải có tên chỉ gồm số (không tính đuôi file). Hỗ trợ PNG/JPG/JPEG/WebP/BMP và MP4. Audio có tên bắt đầu bằng số, hỗ trợ MP3/WAV/M4A/AAC/FLAC/OGG/Opus. Không đọc thư mục con.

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
| 0 → 1s | Ảnh nội dung | Im lặng |
| 1s → D+1 | Ảnh nội dung | Toàn bộ audio chính |
| D+1 → D+3 | Ảnh nội dung | Nghỉ 2 giây (im lặng) |
| D+3 → D+7 | Thẻ kết thúc của nền tảng | outro.mp3 phát một lần ngay khi thẻ xuất hiện, sau đó im lặng |

Tổng thời lượng: D + 7 giây. Ví dụ audio 30 giây → video 37 giây.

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
