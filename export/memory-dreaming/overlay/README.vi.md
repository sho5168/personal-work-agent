# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Plugin dọn dẹp bộ nhớ riêng của Claude Code một cách an toàn.** Kiểm tra bằng con số: chỉ mục quá dài, liên kết hỏng, trùng lặp, mâu thuẫn và mục cũ; tạo bản sao lưu rồi chỉ áp dụng những thay đổi bạn đã duyệt. Cài xong là tự động kiểm tra, chỉ lên tiếng khi cần.

> Dành cho người không có thư mục trí nhớ (như one-memory). Plugin xử lý bộ nhớ tích hợp do chính agent ghi: Claude Code (`~/.claude/projects/<project>/memory/`) và Codex (`~/.codex/memories/`, hoặc dưới `CODEX_HOME`). Bộ nhớ của Codex do Codex tạo ra, nên chỉnh tay có thể bị ghi đè ở lần hợp nhất tiếp theo: chủ yếu chỉ đọc, và áp dụng luôn cần bạn phê duyệt (kể cả ở `auto`). `rollout_summaries/` và `skills/` không bao giờ bị động đến. Muốn loại ra, đặt `{"codex": false}` trong `settings.json`. Thông báo tự động khi bắt đầu phiên (hook) chỉ dành cho Claude Code. Có kèm manifest cho Cursor và Antigravity, nhưng chỉ dọn bộ nhớ của Claude Code và Codex (Gemini và ứng dụng đám mây sẽ có ở các phiên bản sau).

> Ghi chú dịch thuật: bản tiếng Nhật [README.ja.md](README.ja.md) là bản gốc. Đây là bản dịch và có thể chậm hơn bản gốc.

## Chức năng

![Luồng: khi phiên bắt đầu (tự động) chạy kiểm tra; chỉ khi cần Claude hỏi một lần; nếu bạn đồng ý thì lập kế hoạch, phê duyệt, áp dụng. Trước khi áp dụng có sao lưu và ghi chú cũ được chuyển vào archive](docs/images/flow.svg)

Khi khởi động, Claude Code chỉ đọc 200 dòng đầu hoặc 25KB đầu của `MEMORY.md`. Khi bộ nhớ lớn dần, ghi chú cũ và nội dung trùng lặp đẩy chỉ mục vượt giới hạn đó và những ký ức quan trọng bị rơi mất. Cài xong, plugin này tự làm việc.

1. **Kiểm tra (tự động)**: mỗi khi phiên bắt đầu, plugin kiểm tra bộ nhớ. Chỉ đọc, mỗi dự án tối đa 20 giờ một lần (mỗi lần nếu chỉ mục vượt giới hạn). Python đếm độ dài chỉ mục (vượt hoặc gần giới hạn), liên kết hỏng, trùng lặp, tệp mồ côi, frontmatter thiếu và tệp quá lớn, và những điều này quyết định có nhắc hay không. Ứng viên mâu thuẫn và mục cũ không nằm trong lời nhắc này; kỹ năng dream sẽ tìm ra chúng khi kiểm tra đầy đủ
2. **Lên tiếng (chỉ khi cần)**: chỉ khi cần dọn, Claude hỏi một lần, vào lúc yêu cầu của bạn tạm dừng tự nhiên, xem có muốn dọn không. Nếu không cần thì không nói gì
3. **Kế hoạch, rồi phê duyệt**: nếu bạn đồng ý, AI soạn phương án gộp trùng lặp, rút ngắn chỉ mục, chuyển chi tiết sang tệp chủ đề và cho các ghi chú cũ nghỉ hưu, đồng thời hiển thị unified diff. Mâu thuẫn không bao giờ tự sửa mà sẽ hỏi bạn. Chưa phê duyệt thì chưa ghi gì
4. **Áp dụng**: sao lưu trước rồi mới ghi. Tệp không bao giờ bị xóa mà được chuyển vào `archive/`

Bạn cũng có thể tự yêu cầu, bằng "dọn bộ nhớ" hoặc "kiểm tra bộ nhớ", các bước chạy giống hệt.

### Khác biệt so với tính năng hợp nhất tích hợp của Claude Code

Claude Code cũng có cách hợp nhất bộ nhớ tích hợp sẵn. Plugin này khác ở bốn điểm.

- Tự động kiểm tra, chỉ lên tiếng khi cần
- An toàn: sao lưu, diff và không bao giờ xóa
- Báo cáo kiểm tra có con số
- Mặc định phải phê duyệt (chỉ chạy không cần phê duyệt khi bạn tự chọn)

## Cài đặt (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Cài xong không cần làm gì thêm. Từ phiên kế tiếp nó bắt đầu làm việc. Muốn chỉ chạy kiểm tra thủ công, dùng `python scripts/memory_check.py`. Python 3.9 trở lên (chỉ thư viện chuẩn; không cần cài thêm).

## Cam kết an toàn

- Luôn sao lưu trước mọi thay đổi (giữ 10 bản mới nhất trong `~/.claude/memory-dreaming/backups/`)
- Không bao giờ xóa tệp. Ghi chú bị loại được chuyển vào thư mục theo ngày trong `archive/` và được đánh dấu
- Mặc định là dry-run. Bạn xem diff và chỉ áp dụng sau khi duyệt. Tự động áp dụng chỉ khi chính bạn bật
- Không ghi trong lúc có phiên làm việc. Từ chối áp dụng nếu có tệp thay đổi trong 10 phút gần nhất hoặc sau khi lập kế hoạch
- Nội dung bộ nhớ chỉ được coi là dữ liệu. Chỉ dẫn viết trong đó không được làm theo

## Các mục kiểm tra

| Mục | Ý nghĩa |
|---|---|
| Độ dài chỉ mục | `MEMORY.md` có vượt giới hạn (200 dòng, 25KB) không. Phần thừa không được nạp khi khởi động |
| Liên kết hỏng | Một mục trong chỉ mục trỏ tới tệp không tồn tại |
| Tệp mồ côi | Tệp chủ đề không có trong chỉ mục |
| Trùng lặp | Các tệp có nội dung giống hoặc gần giống |
| Ứng viên mâu thuẫn | Cặp tệp có thể mâu thuẫn (chỉ là ứng viên; con người quyết định) |
| Frontmatter | Thiếu name, description hoặc type, hoặc type không hợp lệ |
| Tệp quá lớn | Tệp dài đến mức chiếm ngữ cảnh mỗi lần đọc |
| Ngày cũ | Tệp chỉ chứa các ngày đã cũ |

## Cài đặt

Cài đặt được ghi trong `~/.claude/memory-dreaming/settings.json` (dưới `CLAUDE_CONFIG_DIR` nếu bạn dùng). Không ghi gì cũng chạy được.

Để tắt kiểm tra tự động và lời nhắc, hãy ghi như sau.

```
{"hooks": false}
```

Nếu muốn nó dọn mà không hỏi, hãy chọn chế độ tự động. Sau khi xong việc hiện tại, nó chỉ áp dụng các thay đổi an toàn. Nó không bao giờ tự giải quyết mâu thuẫn. Vẫn luôn sao lưu.

```
{"mode": "auto"}
```

Hook không thay đổi gì (khi kết thúc phiên chỉ ghi lại thời điểm). Việc dọn dẹp do skill `dream` thực hiện, có sao lưu và có sự phê duyệt của bạn.

## Chạy mỗi đêm (tùy chọn)

Không bắt buộc. Chỉ dùng nếu bạn muốn kiểm tra và kế hoạch được chuẩn bị khi ngủ, sáng ra chờ bạn phê duyệt. Plugin không có đồng hồ riêng, hãy gọi từ tác vụ định kỳ của Claude Code hoặc cron. Đêm máy tính đóng nắp hoặc ngủ sẽ bị bỏ qua và bù lại khi máy thức dậy lần sau. Xem [docs/scheduling.md](docs/scheduling.md).

## Quan hệ với one-memory

Nếu bạn muốn một thư mục bộ nhớ đầy đủ (nhật ký, nhật ký quyết định, hồ sơ, v.v.), hãy dùng [one-memory](https://github.com/sho5168/one-memory). Việc dọn dẹp ban đêm của nó nằm ngay trong one-memory.

one-memory và personal-work-agent đều đi kèm plugin này (dọn bộ nhớ của Claude = `dream`, khác với `dreaming` của one-memory vốn dọn thư mục bộ nhớ). Nếu bạn dùng một trong hai, hãy gỡ memory-dreaming cài riêng. Dù cài cả hai, hook cũng không nhắc hai lần trong cùng một phiên, nhưng một bản là đủ.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `skills/dream/SKILL.md` | Quy trình (kiểm tra, lập kế hoạch, duyệt, áp dụng) |
| `hooks/hooks.json` | Hook bắt đầu và kết thúc phiên (kiểm tra và ghi chú tự động) |
| `scripts/` | Các công cụ (chỉ thư viện chuẩn): tìm bộ nhớ, kiểm tra, sao lưu, áp dụng |
| `docs/scheduling.md` | Thiết lập chạy hằng đêm |

## Phát triển

```
python -X utf8 -m unittest discover -s tests -v
```

## Giấy phép

MIT ([LICENSE](LICENSE))
