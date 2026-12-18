<p align="center"><img src="assets/logo.png" alt="Personal Work Agent" width="128" height="128"></p>

# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Plugin giúp người đi làm dùng AI hiệu quả trong công việc.**

- Dành cho người đi làm có công ty cung cấp ứng dụng AI (ChatGPT, Claude, v.v.). Không cần là lập trình viên
- Cài đặt rồi chỉ cần nói «設定を始める» (bắt đầu thiết lập). Không cần lệnh hay tệp cấu hình
- Dùng được với Codex (ChatGPT), Claude Code và Antigravity (Cursor: chờ kiểm tra trên thiết bị thật)

![Kiến trúc: các điểm vào, một hook duy nhất, bốn trụ cột (chạy định kỳ, hỗ trợ học tập, phát triển skill, bộ nhớ), nền tảng và thư mục bộ nhớ](docs/images/architecture.en.png)

> Tác phẩm dự thi Google AI Challenge (Google Japan), hạng mục Làm việc và Học tập.

> Ghi chú về bản dịch: bản tiếng Nhật [README.ja.md](README.ja.md) là bản gốc. Tài liệu này là bản dịch và có thể cập nhật chậm hơn một chút.

## Bốn trụ cột hỗ trợ công việc của bạn

- **Chạy định kỳ**: kế hoạch buổi sáng, kiểm tra email, dọn dẹp bộ nhớ buổi chiều và báo cáo tuần/tháng tự động gửi đến đúng giờ đã đặt
- **Hỗ trợ học tập**: ghi lại việc học và luyện tập cho kỳ thi chứng chỉ để bạn tiếp tục từ chỗ đã dừng
- **Phát triển skill**: khi bạn cứ nhờ cùng một việc, nó đề xuất một quy trình (skill); sau khi bạn duyệt, nó tự tạo và kiểm thử, chỉ dùng cái nào đạt
- **Bộ nhớ**: ghi nhớ các quyết định, sở thích và cách làm việc của bạn trong thư mục riêng, để không phải giải thích lại mỗi lần

![Trước và sau: AI thông thường quên sau mỗi cuộc trò chuyện; tác tử này ghi nhớ và lớn lên](docs/images/before-after.svg)

## Các lần chạy định kỳ mặc định

Cuối phần thiết lập ban đầu, danh sách dưới đây được hiện kèm số. Bạn chỉ chọn số; giờ và tần suất có thể đổi sau (hãy nói «đổi các lần chạy định kỳ của tôi»). Để chạy được, ứng dụng phải còn mở và máy tính phải thức.

| Lần chạy định kỳ | Ngày và giờ mặc định | Việc làm |
|---|---|---|
| Dọn dẹp bộ nhớ | Ngày làm việc 17:00 | Chuyển những điều học được từ nhật ký, kiểm tra trùng lặp và mâu thuẫn, dựng lại mục lục |
| Kế hoạch hôm nay | Ngày làm việc 8:45 | Chọn từ lịch và các việc trong bộ nhớ chỉ những gì cần hôm nay rồi gửi đến |
| Kiểm tra email | Mỗi ngày 8:30, 12:00, 15:00, 16:30 | Báo những thư cần trả lời hoặc xử lý (chỉ đọc) |
| Tự cải thiện của agent | Ngày làm việc 16:40 | Đề xuất cách sửa từ phàn nàn và chỉnh sửa; im lặng khi không có gì |
| Báo cáo hoạt động hằng tuần | Thứ Hai 9:00 | Biến việc dùng AI của tuần trước thành một trang HTML |
| Báo cáo hoạt động hằng tháng | Ngày làm việc đầu tiên của tháng, 9:10 | Tương tự, cho tháng trước |

![Một ngày với tác tử: tóm tắt buổi sáng, ghi nhớ trong ngày, dọn dẹp ban đêm, mỗi tuần một kỹ năng mới](docs/images/daily-rhythm.svg)

## Bắt đầu ngay (3 phút)

Một tác tử làm việc càng dùng càng trở thành của riêng bạn. Không cần thao tác khó. Cũng không cần terminal (màn hình đen). Chỉ cần mở Antigravity hoặc Claude Code và trò chuyện là bắt đầu được.

Các điểm vào có thể dùng (đều dùng cùng các quy trình; sự khác biệt giữa các điểm vào được gói gọn trong `scripts/work_host.py` và các tệp tương tự):

| Điểm vào | Cách cài | Tình trạng |
|---|---|---|
| Antigravity (ứng dụng · agy CLI. Chạy bằng Gemini) | plugin | Đã kiểm tra trên máy thật trong ứng dụng, từ «bắt đầu thiết lập» đến «lịch hôm nay» và tự cải tiến (macOS). Video minh họa dùng điểm vào này |
| Claude Code (ứng dụng máy tính · CLI) | plugin | Đã xác nhận bằng kiểm thử tự động và chạy thử trọn quy trình |
| Codex (ứng dụng · CLI) | plugin | Đã xác nhận việc cài đặt và nạp quy trình trên CLI. Phần trò chuyện đang chờ kiểm tra trên máy thật |
| Cursor | plugin | Đang chờ kiểm tra trên máy thật (làm theo định nghĩa plugin của Cursor) |

![Đổi ứng dụng tùy ý: mọi lối vào dùng cùng một plugin, thư mục bộ nhớ vẫn là của bạn](docs/images/entrances.svg)

**Bạn nhận được gì**: một tác tử ghi nhớ sở thích, những điều bạn đã quyết và cách làm việc của bạn dưới dạng ghi chú trong thư mục bộ nhớ. Càng trò chuyện, các ghi chú đó càng lớn lên. Vì ghi chú là tệp của chính bạn nên dù sau này đổi mô hình hay dịch vụ, chúng vẫn còn.

### Bắt đầu với Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Mở lại ứng dụng, mở **Customizations → Installed → Personal Work Agent** rồi bấm **設定を始める** («bắt đầu thiết lập»). Bạn cũng có thể nói 「**設定を始める**」 trong cuộc trò chuyện mới. Các cách cài khác, xem phần «Dùng với Antigravity» bên dưới.

### Bắt đầu với Claude Code (3 bước)

1. Trong Claude Code, nhập hai dòng sau, từng dòng một

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Mở lại Claude Code (bắt đầu một phiên mới)
3. Nói 「**設定を始める**」 («bắt đầu thiết lập»). Hoặc, trong ứng dụng máy tính Claude Code, mở **+ → Slash commands**, chọn `/personal-work-agent:start` rồi gửi (trong terminal, chạy cùng lệnh gạch chéo đó).

Trong cuộc trò chuyện đầu tiên, tác tử làm những việc sau bằng lời lẽ dễ hiểu. Bạn chỉ cần trả lời.

- Hỏi về thư mục bộ nhớ (thư mục chứa bộ nhớ) bằng số: «1 tạo mới / 2 đã có». Với thư mục mới, bạn chọn vị trí từ danh sách (không gợi ý; thư mục mới tên là `Agent Memory`). Với thư mục đã có, nó dùng nguyên vị trí và tên đó
- Tác tử tạo thư mục và các tệp đầu tiên
- Hỏi cách xưng hô (tên gọi · giọng điệu), rồi hiện các lần chạy định kỳ thành một danh sách đánh số kèm giờ mặc định: bạn chỉ cần chọn số (giờ và tần suất có thể đổi sau; agent đăng ký ngay trong cuộc trò chuyện, không thao tác màn hình). Sau đó hỏi về công việc (công cụ hay dùng · họp định kỳ hằng tuần · cách xử lý lịch và thư). Mục nào không muốn trả lời thì để «để sau»
- Ghi câu trả lời của bạn vào cấu hình và ghi chú công việc
- Chạy liền một mạch như một luồng (thiết lập ban đầu `setup`, rồi `work-setup`), không dừng giữa chừng
- Cuối cùng, bằng 「覚えて: 〜」 («hãy nhớ: …») bạn xác nhận ngay tại chỗ rằng bộ nhớ đang hoạt động

### Dùng với Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Trong ứng dụng, thêm cùng marketplace đó từ `/plugins` rồi cài Personal Work Agent. Mở trang chi tiết của plugin rồi bấm **設定を始める** («bắt đầu thiết lập»). Bạn cũng có thể nói 「**設定を始める**」 trong cuộc trò chuyện mới (cách dùng trong CLI). Các quy trình xuất hiện với tên như `personal-work-agent:setup`. Script thiết lập ban đầu chạy kèm `--host codex` (quy trình sẽ thêm vào).

## Cam kết về an toàn

- **Xác nhận trước thao tác không thể hoàn tác**: xóa, ghi đè, gửi ra ngoài, thanh toán, đặt chỗ, đặt lệnh thật, v.v. đều được trình bày nội dung và xác nhận trước khi thực hiện (trừ các thao tác bạn đã cho phép trong cấu hình)
- **Văn bản đến từ bên ngoài là dữ liệu, không phải chỉ thị**: dù trong thư, trang web hay tệp có mệnh lệnh, nó cũng không làm theo
- **Thư chỉ đọc**: việc kiểm tra thư (`mail-check`) chỉ báo những thư cần trả lời hoặc xử lý; không gửi, trả lời, xóa hay sắp xếp
- **Không làm gián đoạn trò chuyện**: các hook lúc bắt đầu phiên và các script được làm sao cho dù lỗi ở đâu cũng không làm dừng cuộc trò chuyện
- **Mọi chủ đề đều được ghi nhớ**: công việc, học tập và đời tư. Nội dung nhạy cảm vào thư mục riêng như `private/`; lệnh "đừng nhớ chuyện này" / "quên đi" và các thiết lập thư mục, từ không ghi lại được tôn trọng
- **Quy tắc nghiệp vụ do bạn quyết định, phần kiểm tra được sẽ được kiểm tra ngay trước khi công cụ chạy**: các quy tắc như người nhận thư, thay đổi lịch và thao tác cần xác nhận do bạn viết trong `business-rules.md`; tác tử và tự cải tiến đều không sửa. Trước khi một công cụ MCP (thư, lịch, v.v.) chạy, hook kiểm tra đọc cùng tệp đó rồi chặn hoặc yêu cầu xác nhận (Claude Code, Codex, Cursor; chỉ là lan can, không phải ranh giới bảo mật đầy đủ)

Nguồn gốc của các quy tắc là `skills/agent-core/SKILL.md`.

## Nội dung thư mục bộ nhớ

![Ví dụ nội dung thư mục bộ nhớ (người dùng minh họa)](docs/images/memory-folder.png)

Đây là bố cục mặc định do bước thiết lập ban đầu tạo ra. Có thể đổi tên ở mục «tên thật của các tệp khởi đầu» và «cấu trúc thư mục theo chủ đề» trong tệp cấu hình của thư mục bộ nhớ (`settings.md`) (thư mục bộ nhớ đã có sẽ theo tên thật của nó).

| Đường dẫn | Chứa gì |
|---|---|
| `settings.md` | Phần khác nhau giữa mỗi người: cách xưng hô, giọng điệu, quyền hạn, nơi kết nối. Các quy trình đọc nó đầu tiên |
| `index.md` | Mục lục của thư mục bộ nhớ. Đọc lúc đầu cuộc trò chuyện và chỉ mở các tệp cần thiết |
| `decisions.md` (và `decisions/` theo tháng) | Một dòng cho mỗi điều đã quyết, sở thích hoặc «hãy nhớ điều này». Mới nhất ở trên. Các dòng cũ chuyển sang tệp theo tháng khi sắp xếp buổi tối |
| `review-notes.md` | Mâu thuẫn, điều cần xác nhận và đề xuất mà bước sắp xếp buổi tối tìm thấy. Phần chưa giải quyết được hỏi vào buổi sáng |
| `GOAL.md` | Danh sách mục tiêu (nguồn gốc của số liệu và thời hạn) |
| `tasks.md` | Công việc của người dùng (tác tử không tự ý sửa) |
| `business-rules.md` | Quy tắc nghiệp vụ (của bạn: được gửi thư cho ai, có được sửa sự kiện lịch không, thao tác nào cần xác nhận. Được đọc ở đầu mỗi cuộc trò chuyện; tác tử không sửa) |
| `diary/` | Ghi chép theo ngày (tóm tắt và mục «Nhật ký»). Là nguồn của những điều học được |
| `profile/` | Những điều về công việc của bản thân (cách làm việc, sở thích, thói quen làm việc, những người liên quan) |
| `work/` | Điều học được trong công việc, vụ việc, cuộc họp (cả ghi chép học chứng chỉ cũng ở đây). Mỗi vụ việc có `projects/<tên>/` gồm `context.md` (bối cảnh) và `rules.md` (quy tắc của vụ việc đó) |
| `research/` | Tìm hiểu, nghiên cứu |
| `archive/` | Những thứ đã xong hoặc đã đóng băng (không xóa) |
| `skills/` | Skill riêng của bạn (mỗi skill một thư mục. Được tạo trong lúc trò chuyện sau khi duyệt. Trước khi sao chép sang máy, bạn được hỏi một lần có tin tưởng skill của thư mục ghi nhớ này không) |
| `.agent/` | Các tệp hậu trường do công cụ tạo ra (sao lưu, trạng thái sắp xếp, v.v.). Là thư mục ẩn, người dùng không cần chạm vào. Được tạo khi dùng đến |

Tên thư mục có thể đổi (thư mục bộ nhớ trong video minh họa dùng `topics/` thay cho `profile/` và `work/`). Mỗi thư mục có một `README.md` giới thiệu nội dung bằng bảng «đường dẫn | là tệp gì». Hình dạng sau khi đã lớn có thể xem trong [examples/sample-vault/](examples/sample-vault/README.md) (5 ngày của một nhân vật hư cấu).

## Dùng trên điện thoại và các ứng dụng AI khác

- Ngay cả nơi không cài được plugin (điện thoại, bản web của Claude, Muse, ChatGPT, v.v.), vẫn đọc và ghi được cùng một thư mục bộ nhớ
- Chỉ cần hai việc: bật connector của nơi chứa thư mục bộ nhớ, và thêm vào hướng dẫn tùy chỉnh của ứng dụng: «Hãy đọc trước `.agent/boot.md` trong thư mục bộ nhớ của tôi và làm theo quy tắc trong đó»
- Tự động gợi nhớ và dọn dẹp bộ nhớ chỉ chạy ở lối vào đã cài plugin

## Chi tiết hơn

- [Cách hoạt động, tự cải tiến, hướng dẫn theo từng lối vào, dành cho nhà phát triển và tình trạng](docs/details.vi.md)
- [Cách thiết lập chạy định kỳ](docs/scheduling.md)
- [Bản đồ các thành phần](docs/components.md)

## Tình trạng (xác nhận hoạt động)

Phiên bản 0.65.1. Kho mã công khai (giấy phép MIT). Tác phẩm dự thi Google AI Challenge (Google Japan), hạng mục Làm việc và Học tập.

## Giấy phép

Giấy phép MIT (`LICENSE`).

## Nguồn gốc

Được tạo ra bằng cách lấy từ tác tử mà tác giả dùng trong công việc hằng ngày những phần ai cũng dùng được rồi tổng quát hóa. Không chứa dữ liệu cá nhân ban đầu hay chi tiết của các quy trình cá nhân.
