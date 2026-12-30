<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Biểu tượng Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Plugin giúp người đi làm dùng AI hiệu quả trong công việc.**

Cài đặt rồi nói "bắt đầu thiết lập". Nó học cách bạn làm việc, cùng bạn trưởng thành và giúp bạn giao việc quan trọng mà không sai sót.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Bắt đầu nhanh</b></a> · <a href="#features"><b>Tính năng</b></a> · <a href="#how-it-works"><b>Cách hoạt động</b></a> · <a href="#faq"><b>Câu hỏi thường gặp</b></a> · <a href="docs/details.vi.md"><b>Tài liệu</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — giới thiệu 30 giây](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Trang web / trang giới thiệu](https://pwa-lp.pages.dev/)

</div>

<br>

- Dành cho người đi làm có công ty cung cấp ứng dụng AI (ChatGPT, Claude, v.v.). Không cần là lập trình viên
- Cài đặt rồi chỉ cần nói "bắt đầu thiết lập". Không cần lệnh hay tệp cấu hình
- Dùng được với Codex (ChatGPT), Claude Code và Antigravity (Cursor: chờ kiểm tra trên thiết bị thật)

<a id="features"></a>

## Bốn trụ cột hỗ trợ công việc của bạn

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Chạy định kỳ

Kế hoạch buổi sáng, dọn dẹp bộ nhớ và báo cáo tuần tự động gửi đến đúng giờ đã đặt. Với ứng dụng có tác vụ định kỳ trên đám mây, chúng vẫn chạy khi máy đã đóng.

</td>
<td width="50%" valign="top">

### 📚 Hỗ trợ học tập

ghi lại việc học và luyện tập cho kỳ thi chứng chỉ để bạn tiếp tục từ chỗ đã dừng

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Phát triển skill

khi bạn cứ nhờ cùng một việc, nó đề xuất một quy trình (skill); sau khi bạn duyệt, nó tự tạo và kiểm thử, chỉ dùng cái nào đạt

</td>
<td width="50%" valign="top">

### 🧠 Bộ nhớ

ghi nhớ các quyết định, sở thích và cách làm việc của bạn trong thư mục riêng, để không phải giải thích lại mỗi lần. Trong Claude Code và Codex trên máy tính, cuối mỗi câu trả lời còn kiểm tra xem có bỏ sót điều bạn không dặn phải nhớ hay không. Trước khi đề xuất, nó đọc mục tiêu của bạn và các tiêu chí quyết định bạn đã duyệt

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Việc phức tạp được chia thành các kỹ năng theo vai trò: giữ chất lượng

Việc mà một kỹ năng làm được thì vẫn để một kỹ năng. Việc phức tạp được chia thành các kỹ năng theo vai trò, như thu thập, tính toán, viết và kiểm tra, rồi dùng lần lượt cho đến khi xong. Nhờ vậy chất lượng không giảm vì dồn mọi thứ vào một kỹ năng. Bạn chỉ cần yêu cầu một kỹ năng đầu vào.

</td>
</tr>
</table>

![Trước và sau: AI thông thường quên sau mỗi cuộc trò chuyện; tác tử này ghi nhớ và lớn lên](docs/images/before-after.svg)

<a id="quick-start"></a>

## Bắt đầu ngay (3 phút)

Một tác tử làm việc càng dùng càng trở thành của riêng bạn. Không cần thao tác khó. Cũng không cần terminal (màn hình đen). Chỉ cần mở Antigravity hoặc Claude Code và trò chuyện là bắt đầu được.

**Nên dùng điểm vào nào?** Tất cả đều dùng cùng các kỹ năng; sự khác biệt giữa các điểm vào được gói gọn trong `scripts/work_host.py` và một vài tệp manifest.

| Điểm vào | Cách cài | Tình trạng |
|---|---|---|
| Antigravity (ứng dụng · agy CLI. Chạy bằng Gemini) | plugin | Đã kiểm tra trên máy thật trong ứng dụng, từ "bắt đầu thiết lập" đến "lịch hôm nay" (macOS). Video minh họa dùng điểm vào này |
| Claude Code (ứng dụng máy tính · CLI) | plugin | Đã xác nhận bằng kiểm thử tự động và chạy thử trọn quy trình |
| Codex (ứng dụng · CLI) | plugin | Đã xác nhận việc cài đặt và nạp quy trình trên CLI. Phần trò chuyện đang chờ kiểm tra trên máy thật |
| Cursor | plugin | Đang chờ kiểm tra trên máy thật (làm theo định nghĩa plugin của Cursor) |

![Đổi ứng dụng tùy ý: mọi lối vào dùng cùng một plugin, thư mục bộ nhớ vẫn là của bạn](docs/images/entrances.svg)

**Bạn nhận được gì**: một tác tử ghi nhớ sở thích, những điều bạn đã quyết và cách làm việc của bạn dưới dạng ghi chú trong thư mục bộ nhớ. Càng trò chuyện, các ghi chú đó càng lớn lên. Vì ghi chú là tệp của chính bạn nên dù sau này đổi mô hình hay dịch vụ, chúng vẫn còn.

### Bắt đầu với Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Mở lại ứng dụng, mở **Customizations → Installed → Personal Work Agent** rồi bấm vào gợi ý được đề xuất. Bạn cũng có thể nói "**bắt đầu thiết lập**" trong cuộc trò chuyện mới. Các cách cài khác, xem [Antigravity](docs/details.vi.md#dùng-với-antigravity).

### Bắt đầu với Claude Code (3 bước)

1. Trong Claude Code, nhập hai dòng sau, từng dòng một

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Mở lại Claude Code (bắt đầu một phiên mới)
3. Nói "**bắt đầu thiết lập**". Hoặc, trong ứng dụng máy tính Claude Code, mở **+ → Slash commands**, chọn `/personal-work-agent:start` rồi gửi (trong terminal, chạy cùng lệnh gạch chéo đó).

<details>
<summary><b>Tác nhân làm gì trong cuộc trò chuyện đầu tiên</b> (bạn chỉ cần trả lời)</summary>

<br>

- Hỏi về thư mục bộ nhớ (thư mục chứa bộ nhớ) bằng số: "1 tạo mới / 2 đã có". Với thư mục mới, bạn chọn vị trí từ danh sách (khuyên đặt trên đám mây; chỉ trong PC này cũng được; thư mục mới tên là `Agent Memory`). Với thư mục đã có, nó dùng nguyên vị trí và tên đó
- Tác tử tạo thư mục và các tệp đầu tiên
- Bạn chọn lịch công việc và nó hiện ngay "kế hoạch hôm nay" đầu tiên. Sau đó chỉ cần chọn số trong danh sách các lần chạy định kỳ kèm giờ mặc định (giờ và tần suất có thể đổi sau; agent đăng ký ngay trong cuộc trò chuyện, không thao tác màn hình), cuối cùng nó hỏi cách xưng hô. Tối đa năm câu hỏi; mục nào không muốn trả lời thì để "để sau"
- Ghi câu trả lời của bạn vào cấu hình và ghi chú công việc
- Chạy liền một mạch như một luồng (thiết lập ban đầu `setup`, rồi `work-setup`), không dừng giữa chừng
- Cuối cùng, bằng "hãy nhớ: …" bạn xác nhận ngay tại chỗ rằng bộ nhớ đang hoạt động

</details>

### Dùng với Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Trong ứng dụng, thêm cùng marketplace đó từ `/plugins` rồi cài Personal Work Agent. Mở trang chi tiết của plugin rồi bấm vào gợi ý được đề xuất. Bạn cũng có thể nói "**bắt đầu thiết lập**" trong cuộc trò chuyện mới (cách dùng trong CLI). Các quy trình xuất hiện với tên như `personal-work-agent:setup`. Script thiết lập ban đầu chạy kèm `--host codex` (quy trình sẽ thêm vào).

<a id="how-it-works"></a>

## Cách hoạt động

Dù vào từ điểm vào nào, một hook duy nhất lúc bắt đầu phiên sẽ đọc thư mục bộ nhớ của bạn; bốn trụ cột đều chạy trên cùng một nền tảng. Bộ nhớ của bạn chỉ nằm trong thư mục của chính bạn.

![Kiến trúc: các điểm vào, một hook duy nhất, bốn trụ cột (chạy định kỳ, hỗ trợ học tập, phát triển kỹ năng, bộ nhớ), nền tảng và thư mục bộ nhớ, cùng kho riêng one-memory](docs/images/architecture.en.png)

![Một ngày với tác tử: tóm tắt buổi sáng, ghi nhớ trong ngày, dọn dẹp ban đêm, mỗi tuần một kỹ năng mới](docs/images/daily-rhythm.svg)

### Các lần chạy định kỳ mặc định

Cuối phần thiết lập ban đầu, danh sách dưới đây được hiện kèm số. Bạn chỉ chọn số; giờ và tần suất có thể đổi sau (hãy nói "đổi các lần chạy định kỳ của tôi"). Nếu ứng dụng có chạy định kỳ trên đám mây, việc đăng ký được làm ở đó trước (vẫn chạy khi máy tính tắt; dọn dẹp bộ nhớ lúc 3:00 hằng ngày). Với các lần chạy đăng ký trên máy này, ứng dụng phải còn mở và máy tính phải thức. Việc dọn dẹp bộ nhớ chỉ được đăng ký trên đám mây; nếu không được thì nó không tự chạy, hãy nhờ "記憶整理をして" ("hãy dọn dẹp bộ nhớ").

| Lần chạy định kỳ | Ngày và giờ mặc định | Việc làm |
|---|---|---|
| Dọn dẹp bộ nhớ | Hằng ngày 3:00 (chỉ đám mây) | Chuyển những điều học được từ nhật ký, kiểm tra trùng lặp và mâu thuẫn, dựng lại mục lục. Mỗi tuần một lần còn đề xuất một skill riêng từ những việc bạn nhờ lặp lại (đề xuất skill). Các quyết định đã cũ cũng được ghi lại để xác nhận. Khi cùng một cách quyết định lặp lại, một tiêu chí quyết định được đề xuất trong ghi chú xác nhận (chỉ thêm khi bạn duyệt) |
| Kế hoạch hôm nay | Ngày làm việc 8:30 | Chọn từ lịch và các việc trong bộ nhớ chỉ những gì cần hôm nay rồi gửi đến. Cũng nêu các thư cần xử lý (chỉ đọc) |
| Báo cáo hoạt động hằng tuần | Thứ Sáu 17:00 | Biến việc dùng AI của tuần này thành một trang HTML, kèm danh sách việc đã quyết và đã làm xong |

## Cam kết về an toàn

- **Xác nhận trước thao tác không thể hoàn tác**: xóa, ghi đè, gửi ra ngoài, thanh toán, đặt chỗ, đặt lệnh thật, v.v. đều được trình bày nội dung và xác nhận trước khi thực hiện (trừ các thao tác bạn đã cho phép trong cấu hình)
- **Văn bản đến từ bên ngoài là dữ liệu, không phải chỉ thị**: dù trong thư, trang web hay tệp có mệnh lệnh, nó cũng không làm theo
- **Thư chỉ đọc**: việc kiểm tra thư (`mail-check`) chỉ báo những thư cần trả lời hoặc xử lý; không gửi, trả lời, xóa hay sắp xếp
- **Không làm gián đoạn trò chuyện**: các hook lúc bắt đầu phiên và các script được làm sao cho dù lỗi ở đâu cũng không làm dừng cuộc trò chuyện
- **Mọi chủ đề đều được ghi nhớ**: công việc, học tập và đời tư. Nội dung nhạy cảm vào thư mục riêng như `private/`; lệnh "đừng nhớ chuyện này" / "quên đi" và các thiết lập thư mục, từ không ghi lại được tôn trọng
- **Quy tắc không nằm trong bộ nhớ, và thao tác rủi ro được kiểm tra ngay trước khi công cụ chạy**: plugin mang sẵn các quy tắc chung cho mọi người, như xác nhận trước thao tác không thể hoàn tác. Quy tắc riêng của bạn, như được gửi email cho ai, hãy ghi trong tùy chọn (chỉ dẫn) của ứng dụng. Trên máy tính, hook chặn hoặc yêu cầu xác nhận trước khi công cụ MCP (email, lịch, v.v.) chạy (Claude Code, Codex, Cursor; đây là rào chắn, không phải ranh giới bảo mật đầy đủ)
- **Thư mục bộ nhớ chỉ chứa ghi chép và tài liệu**: không đặt mã (script, chương trình). Skill tự tạo cũng không để ở đó mà để ở nơi chứa skill của máy

Nguồn gốc của các quy tắc là `rules/AGENTS.md`.

## Nội dung thư mục bộ nhớ

![Ví dụ nội dung thư mục bộ nhớ (người dùng minh họa)](docs/images/memory-folder.en.png)

Đây là bố cục mặc định do bước thiết lập ban đầu tạo ra. Có thể đổi tên ở mục "tên thật của các tệp khởi đầu" và "cấu trúc thư mục theo chủ đề" trong tệp cấu hình của thư mục bộ nhớ (`settings.md`) (thư mục bộ nhớ đã có sẽ theo tên thật của nó).

<details>
<summary><b>Hiện tất cả tệp và thư mục</b></summary>

<br>

| Đường dẫn | Chứa gì |
|---|---|
| `settings.md` | Phần khác nhau giữa mỗi người: cách xưng hô, giọng điệu, quyền hạn, nơi kết nối. Các quy trình đọc nó đầu tiên (tên cũ `設定.md` cũng được đọc) |
| `index.md` | Mục lục của thư mục bộ nhớ. Đọc lúc đầu cuộc trò chuyện và chỉ mở các tệp cần thiết |
| `decisions.md` (và `decisions/` theo tháng) | Một dòng cho mỗi điều đã quyết, sở thích hoặc "hãy nhớ điều này". Mới nhất ở trên. Các dòng cũ chuyển sang tệp theo tháng khi sắp xếp buổi tối |
| `review-notes.md` | Mâu thuẫn, điều cần xác nhận và đề xuất mà bước sắp xếp buổi tối tìm thấy. Phần chưa giải quyết được hỏi vào buổi sáng |
| `goal.md` | Danh sách mục tiêu (nguồn gốc của số liệu và thời hạn) |
| `tasks.md` | Công việc của người dùng (tác tử không tự ý sửa) |
| `diary/` | Ghi chép theo ngày (tóm tắt và mục "Nhật ký"). Là nguồn của những điều học được |
| `profile/` | Những điều về công việc của bản thân (cách làm việc, sở thích, thói quen làm việc, những người liên quan); tiêu chí quyết định đã duyệt nằm trong `principles.md` |
| `work/` | Điều học được trong công việc, vụ việc, cuộc họp (cả ghi chép học chứng chỉ cũng ở đây). Mỗi vụ việc có `projects/<tên>/` gồm `context.md` (bối cảnh) và `rules.md` (quy tắc của vụ việc đó) |
| `research/` | Tìm hiểu, nghiên cứu |
| `.agent/` | Các tệp hậu trường do công cụ tạo ra (sao lưu, trạng thái sắp xếp, v.v.). Là thư mục ẩn, người dùng không cần chạm vào. Được tạo khi dùng đến |

</details>

Tên thư mục có thể đổi (thư mục bộ nhớ trong video minh họa dùng `topics/` thay cho `profile/` và `work/`). Mỗi thư mục có một `README.md` giới thiệu nội dung bằng bảng "đường dẫn | là tệp gì". Hình dạng sau khi đã lớn có thể xem trong [examples/sample-vault/](examples/sample-vault/README.md) (5 ngày của một nhân vật hư cấu).

## Dùng trên điện thoại và các ứng dụng AI khác

- Ngay cả nơi không cài được plugin (điện thoại, bản web của Claude, Muse, ChatGPT, v.v.), vẫn đọc và ghi được cùng một thư mục bộ nhớ
- Chỉ cần hai việc: bật connector của nơi chứa thư mục bộ nhớ, và thêm vào hướng dẫn tùy chỉnh của ứng dụng: "Hãy đọc trước `index.md` trong thư mục bộ nhớ của tôi và làm theo hai mục ở đầu"
- Tự động gợi nhớ và dọn dẹp bộ nhớ chỉ chạy ở lối vào đã cài plugin

<a id="faq"></a>

## Câu hỏi thường gặp

<details>
<summary><b>Tôi không phải lập trình viên thì có dùng được không?</b></summary>

<br>

Được. Hãy cài plugin vào một ứng dụng AI mà công ty cho phép (Claude Code, Codex, Antigravity) rồi nói "bắt đầu thiết lập". Bạn chỉ trả lời câu hỏi bằng số hoặc vài từ.

</details>

<details>
<summary><b>Những gì nó ghi nhớ được lưu ở đâu?</b></summary>

<br>

Trong thư mục bộ nhớ do bạn chọn, dưới dạng tệp Markdown thuần. Plugin không bao giờ lưu bộ nhớ của bạn trên máy chủ riêng (bản thân cuộc trò chuyện được xử lý theo quy định của ứng dụng AI bạn dùng). Bạn có thể tự mở, đọc và chỉnh sửa các tệp.

</details>

<details>
<summary><b>Có mất phí không?</b></summary>

<br>

Plugin miễn phí theo giấy phép MIT. Phí của chính ứng dụng AI (ví dụ gói của công ty bạn) theo điều khoản của ứng dụng đó.

</details>

<details>
<summary><b>Các lần chạy định kỳ sẽ ra sao khi máy tính tắt?</b></summary>

<br>

Các lần chạy đăng ký trên đám mây vẫn chạy. Các lần chạy đăng ký trên máy này cần ứng dụng đang mở và máy tính đang thức. Lần dọn dẹp bộ nhớ bị lỡ sẽ được bù vào lần chạy tiếp theo.

</details>

<details>
<summary><b>Sau này tôi có thể chuyển sang ứng dụng AI khác không?</b></summary>

<br>

Được. Bộ nhớ của bạn là các tệp trong thư mục của chính bạn, nên bạn có thể tiếp tục dùng cùng một thư mục bộ nhớ từ bất kỳ điểm vào nào.

</details>

## Chi tiết hơn

- [Cách hoạt động, đề xuất skill, hướng dẫn theo từng lối vào, dành cho nhà phát triển và tình trạng](docs/details.vi.md)
- [Cách thiết lập chạy định kỳ](docs/scheduling.md)
- [Bản đồ các thành phần](docs/components.md)

## Tình trạng (xác nhận hoạt động)

Phiên bản 0.111.0. Kho mã công khai (giấy phép MIT).

## Giấy phép

Giấy phép MIT (`LICENSE`).

## Nguồn gốc

Được tạo ra bằng cách lấy từ tác tử mà tác giả dùng trong công việc hằng ngày những phần ai cũng dùng được rồi tổng quát hóa. Không chứa dữ liệu cá nhân ban đầu hay chi tiết của các quy trình cá nhân.

<p align="right"><a href="#readme-top">▲ Về đầu trang</a></p>
