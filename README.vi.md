# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Một plugin giúp những người đi làm chưa dùng AI thạo có thể tự xây dựng tác tử AI riêng của mình, ngay trong môi trường của mình.**

![Kiến trúc: các điểm vào, một hook duy nhất, bốn trụ cột (chạy định kỳ, hỗ trợ học tập, phát triển skill, bộ nhớ), nền tảng và thư mục bộ nhớ; PWA là nguồn duy nhất, xuất ra one-memory và memory-dreaming](docs/images/architecture.en.png)

Nó học công việc của bạn từ những cuộc trò chuyện hằng ngày, tự tạo ra các skill (quy trình) và càng dùng càng trở thành của riêng bạn. Nó ghi nhớ mọi chủ đề (công việc, học tập và đời tư); nội dung nhạy cảm vào thư mục riêng, và "đừng nhớ chuyện này" cùng các thiết lập của bạn luôn được tôn trọng. Có thể dùng như plugin của Antigravity, Claude Code, Codex và Cursor (đang chờ kiểm tra trên máy thật).

> Tác phẩm dự thi Google AI Challenge (Google Japan), hạng mục Làm việc và Học tập.

> Ghi chú về bản dịch: bản tiếng Nhật [README.ja.md](README.ja.md) là bản gốc. Tài liệu này là bản dịch và có thể cập nhật chậm hơn một chút.

## Làm được gì

![Trước và sau: AI thông thường quên sau mỗi cuộc trò chuyện; tác tử này ghi nhớ và lớn lên](docs/images/before-after.svg)

- **Bắt đầu bằng trò chuyện**: chỉ cần gửi 「設定を始める」 («bắt đầu thiết lập») rồi trả lời các câu hỏi. Thư mục để lưu bộ nhớ và các lần chạy định kỳ như lịch buổi sáng, sắp xếp buổi tối, kiểm tra tự cải tiến sẽ được chuẩn bị đầy đủ. Không cần gõ lệnh hay viết tệp cấu hình
- **Càng dùng càng lớn**: mỗi lần trò chuyện, nó ghi nhớ những gì bạn đã quyết định và cách bạn làm việc. Cuối ngày nó sắp xếp bộ nhớ bằng «dreaming», còn «Tự cải thiện của agent» đề xuất kỹ năng mới từ những phàn nàn và chỉnh sửa trong các cuộc trò chuyện; sau khi bạn đồng ý, nó tự tạo, kiểm thử, và chỉ dùng từ đó trở đi nếu đạt
- **Bộ nhớ là của bạn**: bộ nhớ và skill được lưu thành các tệp văn bản thông thường trong thư mục bạn chọn. Plugin giống nhau với mọi người; thứ khác nhau chỉ là thư mục bộ nhớ
- **Dừng đúng chỗ cần dừng**: trước những thao tác không thể hoàn tác như xóa, gửi, thanh toán, nó luôn trình bày nội dung và xin xác nhận
- **Chỉ bốn trụ cột**: chạy định kỳ, hỗ trợ học tập, phát triển kỹ năng và bộ nhớ. Mỗi bộ phận chỉ làm một việc và nối với nhau bằng những giao ước nhỏ (`docs/components.md`)
- **Cập nhật không làm cấu hình bị cũ**: sau khi cập nhật, cấu hình và các lần chạy định kỳ của người đang dùng được tự động giữ đúng dạng mặc định hiện tại (`docs/defaults.md`). Những gì bạn tự thay đổi sẽ không bao giờ bị đụng đến (`docs/upkeep.md`)

### Các lần chạy định kỳ mặc định

Cuối phần thiết lập ban đầu, danh sách dưới đây được hiện kèm số. Bạn chỉ chọn số; giờ và tần suất có thể đổi sau (hãy nói «đổi các lần chạy định kỳ của tôi»). Để chạy được, ứng dụng phải còn mở và máy tính phải thức.

| Lần chạy định kỳ | Ngày và giờ mặc định | Việc làm |
|---|---|---|
| Dọn dẹp bộ nhớ | Ngày làm việc 17:00 | Chuyển những điều học được từ nhật ký, kiểm tra trùng lặp và mâu thuẫn, dựng lại mục lục |
| Kế hoạch hôm nay | Ngày làm việc 8:45 | Chọn từ lịch và các việc trong bộ nhớ chỉ những gì cần hôm nay rồi gửi đến |
| Kiểm tra email | Mỗi ngày 8:30, 12:00, 15:00, 16:30 | Báo những thư cần trả lời hoặc xử lý (chỉ đọc) |
| Tự cải thiện của agent | Ngày làm việc 16:40 | Đề xuất cách sửa từ phàn nàn và chỉnh sửa; im lặng khi không có gì |
| Báo cáo hoạt động hằng tuần | Thứ Hai 9:00 | Biến việc dùng AI của tuần trước thành một trang HTML |
| Báo cáo hoạt động hằng tháng | Ngày làm việc đầu tiên của tháng, 9:10 | Tương tự, cho tháng trước |

## Cách hoạt động

![Một ngày với tác tử: tóm tắt buổi sáng, ghi nhớ trong ngày, dọn dẹp ban đêm, mỗi tuần một kỹ năng mới](docs/images/daily-rhythm.svg)

Thư mục bộ nhớ là một thư mục bình thường chứa các tệp Markdown. Không cần ứng dụng đặc biệt: mở được bằng bất kỳ trình soạn thảo văn bản nào, hoặc từ thư mục đồng bộ như Google Drive. Liên kết được viết bằng liên kết tương đối chuẩn `[tên](đường-dẫn.md)`.

Quá trình trò chuyện trở thành bộ nhớ và lớn dần gồm bốn bước trong sơ đồ. Càng dùng nhiều, thư mục bộ nhớ càng khớp với bạn.

1. **Đọc**: khi bắt đầu phiên, vị trí thư mục bộ nhớ, các điểm chính của tệp cấu hình, mục lục, các dòng mới nhất của nhật ký quyết định, các ghi chú kiểm tra chưa giải quyết và quy tắc ghi được nạp tự động (`scripts/memory_boot.py`. Với Claude Code, nạp qua `hooks/hooks.json` của plugin; với Antigravity, Codex và Cursor, nạp qua hook của từng điểm vào). Khi thư mục bộ nhớ dùng qua trình kết nối, quy tắc đọc qua trình kết nối sẽ được nạp
2. **Ghi**: trong lúc trò chuyện, nó ghi ngay những điều đã quyết, sở thích và các «hãy nhớ điều này» vào đầu `decisions.md`; những điều về công việc của bản thân vào `profile/`; và cuối mỗi lượt vào mục «Nhật ký» của nhật ký ngày trong `diary/`
3. **Sắp xếp bộ nhớ (cuối ngày · `dreaming`)**: chuyển những điều học được từ nhật ký sang `profile/` và các nơi khác, kiểm tra trùng lặp, phình to và mâu thuẫn, rồi dựng lại mục lục. Những chỗ ghi chép không khớp được ghi vào ghi chú kiểm tra và hỏi người dùng trong «lịch hôm nay» sáng hôm sau. Những cuộc trò chuyện quên ghi được tìm trong nhật ký trò chuyện cục bộ rồi bổ sung vào nhật ký ngày (`scripts/diary_backfill.py`. Chỉ Claude Code. Toàn văn cuộc trò chuyện không được lưu)
4. **Nuôi lớn (ngày làm việc 16:40 · `self-improvement`)**: đề xuất cách sửa từ những phàn nàn và chỉnh sửa trong trò chuyện; nếu được duyệt thì tạo skill, kiểm thử, và chỉ bắt đầu dùng những skill đạt (xem «Cơ chế tự sửa» bên dưới)

Cách kích hoạt các lần chạy buổi tối và buổi sáng (chạy định kỳ của ứng dụng máy tính Claude, Codex và Antigravity; chỉ cần nhờ «hãy thiết lập chạy định kỳ» là tác tử tạo giúp) có trong `docs/scheduling.md`. Quy tắc đọc và ghi bộ nhớ có trong `skills/memory-conventions`. Muốn dừng, dùng biến môi trường `WORK_AGENT_MEMORY_BOOT=0` (chỉ dừng việc nạp tự động lúc bắt đầu phiên).

## Cơ chế tự sửa (tự cải tiến)

![Cơ chế tự sửa: phàn nàn thành đề xuất, kỹ năng được duyệt chỉ dùng khi đã qua kiểm thử](docs/images/self-improvement.svg)

Vào các ngày làm việc lúc 16:40, một lần chạy định kỳ (`self-improvement`) xem lại 7 ngày gần nhất của nhật ký, nhật ký quyết định và ghi chú xác nhận để tìm phàn nàn, chỉnh sửa, việc phải làm lại và yêu cầu lặp lại, rồi đề xuất tối đa ba cách sửa. Nó không bao giờ đề xuất chỉ dựa trên phỏng đoán: chỉ khi việc đó xảy ra ít nhất hai lần, hoặc người dùng phàn nàn rõ ràng. Ngày không có gì để đề xuất thì nó kết thúc lặng lẽ, không báo gì.

Sau khi được duyệt, quy trình tiến hành theo thứ tự sau. **Cho đến khi vượt qua kiểm thử, nó không được đưa vào phiên bản bạn dùng hằng ngày.**

1. **Định ra điều kiện đạt trước**: từ sự việc làm nảy sinh đề xuất, viết 2 đến 5 điều kiện dạng «trong tình huống này nếu hoạt động như thế này thì đạt»
2. **Tạo skill**: tạo trong `skills/<tên>/SKILL.md` của thư mục bộ nhớ (`skill-template` · `skill-architecture`)
3. **Kiểm thử**: chạy một lần với dữ liệu giả và nơi xuất chưa dùng, rồi chấm từng điều kiện là đạt hay không đạt (`skill-harness` · `skill-test`). Nếu không đạt thì sửa và làm lại tối đa 2 lần, vẫn không được thì bỏ qua
4. **Bắt đầu dùng**: nếu đạt thì đưa vào phiên bản dùng hằng ngày và ghi vào nhật ký quyết định
5. **Kiểm tra xem có hiệu quả không**: từ tuần sau, xem trong nhật ký những phàn nàn cùng loại có giảm không. Nếu 2 tuần liền không đổi, đề xuất khôi phục hoặc sửa lại

### Skill riêng của bạn

Khi bạn nhờ cùng một việc nhiều lần hoặc nói rằng cần sửa gì đó, bước kiểm tra định kỳ (`self-improvement`) sẽ đề xuất «bạn có muốn tạo một quy trình như thế này không?». Chỉ cần trả lời «nhờ bạn» là tác tử tạo trong lúc trò chuyện. Người dùng không cần chạm vào tệp hay gõ lệnh.

- Skill riêng được đặt trong `skills/` của thư mục bộ nhớ, mỗi skill một thư mục (tách biệt với các skill chuẩn của plugin)
- Mỗi lần bắt đầu trò chuyện, danh sách được tự động báo cho tác tử và được sao chép sang dạng mà điểm vào hiện tại có thể dùng trực tiếp, tại nơi đặt skill cá nhân của nó (nơi đặt xem bảng host bên dưới) (`scripts/memory_boot.py`. Muốn dừng, biến môi trường `WORK_AGENT_SKILL_SYNC=0`). Nếu trên máy đã có skill khác trùng tên, nó không ghi đè mà hỏi xem có đổi tên không. Không bao giờ xóa
- Khi thư mục bộ nhớ dùng qua trình kết nối, không sao chép sang máy tính mà tác tử đọc danh sách trong `skills/` rồi dùng

## Cấu trúc lồng nhau (kèm one-memory)

![Quan hệ lồng nhau: personal-work-agent chứa one-memory (gồm kỹ năng dreaming và các script dùng chung). personal-work-agent là bản gốc và one-memory được xuất ra từ đó. Chỉ cài một trong hai](docs/images/nested.svg)

Phần bộ nhớ (đọc và ghi bộ nhớ, thiết lập lần đầu, hook, dọn dẹp ban đêm) là bản sao nguyên vẹn của [one-memory](https://github.com/sho5168/one-memory). Chỉ plugin này mới có các chức năng công việc: lịch, thư, tác vụ, kỹ năng riêng, biểu đồ mức dùng AI, tự cải thiện.

- **Chỉ cài một trong hai.** Cài chồng sẽ có hai `dreaming` trùng tên nằm cạnh nhau. Đã cài plugin này thì không cần one-memory
- Bản gốc duy nhất là personal-work-agent. one-memory và memory-dreaming được tạo từ đây bằng `tools/export_plugin.py` và không sửa ở bên đó

## Sắp xếp bộ nhớ riêng của agent (đã kèm memory-dreaming)

Plugin này kèm sẵn [memory-dreaming](https://github.com/sho5168/memory-dreaming), dùng để sắp xếp bộ nhớ riêng của Claude Code (auto memory: `MEMORY.md` và các tệp chủ đề dưới `~/.claude/projects/`) và của Codex (`~/.codex/memories/`). Việc này khác với việc sắp xếp thư mục bộ nhớ (`dreaming`).

- Skill `dream`: kiểm tra, lập kế hoạch, phê duyệt, áp dụng. Mặc định là đề xuất rồi chờ bạn phê duyệt
- Khi bắt đầu phiên, nó kiểm tra ở chế độ chỉ đọc và chỉ báo khi có điều đáng chú ý. Khi kết thúc phiên, nó chỉ ghi lại thời gian
- Luôn sao lưu trước khi thay đổi. Không bao giờ xóa tệp, mà chuyển vào `archive/`
- Để tắt hook, ghi `{"hooks": false}` vào `~/.claude/memory-dreaming/settings.json`
- Bộ nhớ của Codex do Codex tạo ra, nên sửa tay có thể bị ghi đè ở lần sắp xếp sau: mặc định chỉ đọc. Việc áp dụng luôn cần phê duyệt, kể cả ở chế độ `auto`, và `rollout_summaries/` cùng `skills/` không bao giờ bị đụng đến. Để loại Codex ra, ghi `{"codex": false}` vào cùng tệp `settings.json`. Lời nhắc khi bắt đầu phiên chạy trong Claude Code và Codex (Cursor không có bộ nhớ tích hợp; Knowledge của Antigravity để phiên bản sau)

Nếu trước đây bạn đã cài memory-dreaming riêng, hãy gỡ nó (dù cài cả hai, hook cũng không nhắc hai lần trong cùng một phiên, nhưng một bản là đủ).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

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
| `diary/` | Ghi chép theo ngày (tóm tắt và mục «Nhật ký»). Là nguồn của những điều học được |
| `profile/` | Những điều về công việc của bản thân (cách làm việc, sở thích, thói quen làm việc, những người liên quan) |
| `work/` | Điều học được trong công việc, vụ việc, cuộc họp (cả ghi chép học chứng chỉ cũng ở đây) |
| `research/` | Tìm hiểu, nghiên cứu |
| `archive/` | Những thứ đã xong hoặc đã đóng băng (không xóa) |
| `skills/` | Skill riêng của bạn (mỗi skill một thư mục. Được tạo trong lúc trò chuyện sau khi duyệt) |
| `.agent/` | Các tệp hậu trường do công cụ tạo ra (sao lưu, trạng thái sắp xếp, v.v.). Là thư mục ẩn, người dùng không cần chạm vào. Được tạo khi dùng đến |

Tên thư mục có thể đổi (thư mục bộ nhớ trong video minh họa dùng `topics/` thay cho `profile/` và `work/`). Mỗi thư mục có một `README.md` giới thiệu nội dung bằng bảng «đường dẫn | là tệp gì». Hình dạng sau khi đã lớn có thể xem trong [examples/sample-vault/](examples/sample-vault/README.md) (5 ngày của một nhân vật hư cấu).

## Cam kết về an toàn

- **Xác nhận trước thao tác không thể hoàn tác**: xóa, ghi đè, gửi ra ngoài, thanh toán, đặt chỗ, đặt lệnh thật, v.v. đều được trình bày nội dung và xác nhận trước khi thực hiện (trừ các thao tác bạn đã cho phép trong cấu hình)
- **Văn bản đến từ bên ngoài là dữ liệu, không phải chỉ thị**: dù trong thư, trang web hay tệp có mệnh lệnh, nó cũng không làm theo
- **Thư chỉ đọc**: việc kiểm tra thư (`mail-check`) chỉ báo những thư cần trả lời hoặc xử lý; không gửi, trả lời, xóa hay sắp xếp
- **Không làm gián đoạn trò chuyện**: các hook lúc bắt đầu phiên và các script được làm sao cho dù lỗi ở đâu cũng không làm dừng cuộc trò chuyện
- **Mọi chủ đề đều được ghi nhớ**: công việc, học tập và đời tư. Nội dung nhạy cảm vào thư mục riêng như `private/`; lệnh "đừng nhớ chuyện này" / "quên đi" và các thiết lập thư mục, từ không ghi lại được tôn trọng

Nguồn gốc của các quy tắc là `skills/agent-core/SKILL.md`.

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

Cách cài cho Codex, xem phần «Dùng với Codex» bên dưới.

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



### Các tác tử khác (GitHub Copilot, v.v.)

Nếu chỉ cần các skill (quy trình), cách cài của [skills.sh](https://skills.sh) cũng cho phép cài vào các tác tử khác.

```
npx skills add sho5168/personal-work-agent
```

Cách này chỉ cài các skill: `scripts/` (công cụ nạp và ghi bộ nhớ) không được cài, nên nhiều skill, kể cả việc nạp bộ nhớ, không chạy đầy đủ. Chỉ dùng để thử các skill; để có đầy đủ chức năng, hãy dùng một trong các điểm vào «plugin» ở bảng trên.

### Cài từ terminal (cho người dùng nâng cao)

Dán một dòng vào terminal là thực hiện luôn một mạch: thêm plugin, thiết lập ban đầu và kiểm tra. Vị trí thư mục bộ nhớ có thể quyết định qua hội thoại.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Điều kiện là có Python 3.9 trở lên và lệnh của điểm vào cần cài (mặc định là `claude` của Claude Code; chọn bằng `--host` thì Codex là `codex`, Antigravity là `agy` hoặc git, Cursor là git). Nếu thiếu, nó đưa ra hướng dẫn và dừng. Không dùng quyền quản trị (sudo)
- Việc nạp tự động lúc bắt đầu trò chuyện của Claude Code do `hooks/hooks.json` của plugin đảm nhiệm. Nếu phiên bản trước đã đăng ký nó trong cài đặt của chính bạn (`~/.claude/settings.json`), `install.sh` / `install.ps1` sẽ gỡ ra để không bị nạp hai lần (muốn tự gỡ thì dùng `setup.py --claude-autoload off`)
- Nếu đã clone, `bash install.sh --local` (Windows là `.\install.ps1 -Local`) sẽ cài từ bản clone đó
- Khi cài không qua hội thoại, dùng `--vault <đường-dẫn>` (`--yes` một mình không bao giờ chọn vị trí) (Windows là `-Yes` · `-Vault`). Khi cài vào Antigravity, Codex hoặc Cursor, dùng `--host antigravity` · `--host codex` · `--host cursor` (Windows là `-Entrance`; Cursor được đặt ở `~/.cursor/plugins/local/personal-work-agent`). Với thư mục bộ nhớ qua trình kết nối, dùng `--connector "<mô tả vị trí>"`
- Về môi trường dùng một lần trên đám mây hoặc triển khai tự động cho nhóm, xem [docs/cloud.md](docs/cloud.md)

### Kiểm tra (doctor)

Nếu sau khi cài mà chạy không ổn, hãy chạy lệnh này. Nó kiểm tra Python, `claude`, plugin, cấu hình, thư mục bộ nhớ, các tệp đầu tiên và hook, rồi hiển thị ✓/✗ cùng cách sửa. Thêm `--json` sẽ xuất cả kết quả cho máy đọc.

```
python3 -X utf8 scripts/doctor.py
```

Nó cũng có ở vị trí sau khi cài plugin (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<phiên-bản>/scripts/doctor.py`). `install.sh` và `install.ps1` tự động chạy nó ở cuối.

### Khi muốn gỡ

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

Thư mục bộ nhớ và tệp cấu hình (`~/.work-agent/config.json`) không bị xóa.

## Triết lý

**Plugin dành cho những người đi làm chưa dùng thạo AI. Làm cho việc cá nhân hóa trở nên dễ dàng rồi trao tận tay bạn.**

- Để ai cũng có thể xây dựng «tác tử của riêng mình» mà không cần thao tác khó. Nó lớn lên nhờ trò chuyện, không phải nhờ cài đặt hay lệnh
- Plugin chỉ chứa phần cốt lõi chung cho mọi người (cơ chế bộ nhớ, cơ chế nuôi lớn, các cam kết cơ bản)
- Những thứ chỉ thuộc về riêng một người (bộ nhớ, skill riêng) được tạo dần, sau khi tải về, trong thư mục bộ nhớ mà người đó chọn và trong máy tính của họ
- Lời lẽ hiển thị cho người dùng không dùng thuật ngữ chuyên môn

## Quan điểm

- Điều quan trọng là cơ chế xung quanh tác tử: cách lưu bộ nhớ, quy trình (skill), tiêu chí phán đoán, kết nối với công cụ, vòng lặp kiểm chứng
- Những gì tích lũy từ cá nhân hóa (bộ nhớ, quy trình, tiêu chí phán đoán) được đặt trong **các tệp phía người dùng**. «Khuôn» đã lớn lên vẫn nằm trong tay người dùng
- Bản thân plugin là harness (bộ khung vận hành): càng dùng càng khớp với người đó

## Cách dùng theo từng điểm vào

### Dùng với Antigravity

Có thể dùng như plugin của Google Antigravity (cả ứng dụng lẫn CLI `agy`). Định nghĩa là `.antigravity-plugin/plugin.json`, hook lúc bắt đầu phiên là `hooks.json` ở thư mục gốc, quy tắc thường trực là `rules/AGENTS.md`. Các quy trình (`skills/`) được tự động phát hiện.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Nếu không có `agy`, hãy clone vào nơi đặt plugin rồi mở lại ứng dụng.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Trong ứng dụng, mở **Customizations → Installed → Personal Work Agent** rồi bấm **設定を始める** («bắt đầu thiết lập»). Bạn cũng có thể nói 「**設定を始める**」 trong cuộc trò chuyện mới (khi dùng CLI, hoặc khi không thấy nút). Script thiết lập ban đầu chạy kèm `--host antigravity` (quy trình sẽ thêm vào). Nếu làm thủ công:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Điểm khác biệt:

- Các điểm chính của bộ nhớ được nạp qua hook lúc bắt đầu phiên (`hooks.json`) (đã xác nhận chạy được trong ứng dụng). Nếu không nạp được, tác tử theo `rules/AGENTS.md` tự chạy `hook.py session-start --host antigravity --print` để đọc
- Nơi sao chép skill riêng là `~/.gemini/config/skills`
- Nếu thư mục bộ nhớ nằm ngoài không gian làm việc, mỗi lần đọc hoặc ghi tệp đều bị hỏi xin phép. Chọn «luôn cho phép» thì từ sau sẽ không hỏi nữa
- Nếu script thiết lập ban đầu không ghi được tệp cấu hình do tính năng bảo mật, tác tử sẽ trực tiếp ghi nội dung đã hiển thị
- Kiểm tra bằng `python3 -X utf8 scripts/doctor.py --host antigravity`

Việc không làm được: đọc lại nhật ký trò chuyện (`diary_backfill.py`) chỉ có ở Claude Code.

### Dùng với Claude Code

Quy trình là «cài đặt → thiết lập ban đầu (chọn vị trí thư mục bộ nhớ)».

Cách cài là «Bắt đầu ngay» ở trên (cài như plugin. Nên dùng) hoặc phương pháp B bên dưới, **chỉ chọn một trong hai** (cài cả hai thì cùng một quy trình bị trùng lặp). Trong ứng dụng Claude, có thể thêm cùng kho mã này như plugin tự tạo.

#### Phương pháp B: cài bằng liên kết tượng trưng (khi không dùng plugin)

Clone kho mã, rồi liên kết từng thư mục trong `skills/` vào `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Thiết lập ban đầu (chọn vị trí thư mục bộ nhớ)

Chỉ làm một lần ngay sau khi cài. Vị trí thư mục bộ nhớ (thư mục đặt bộ nhớ và cấu hình) do người dùng quyết định. Khi chưa quyết định, các script dùng thư mục bộ nhớ sẽ hướng dẫn thiết lập ban đầu rồi dừng.

```
python -X utf8 scripts/setup.py
```

- Danh sách vị trí được hiển thị. Các thư mục đồng bộ tìm thấy (OneDrive của công ty, thư mục SharePoint đã đồng bộ, OneDrive cá nhân, iCloud Drive, Google Drive, Dropbox, Box — trên macOS, Windows hoặc Linux) được liệt kê kèm mô tả đơn giản, sau đó là "chỉ trong PC này" `~/Documents/Agent Memory` (`~/Agent Memory` nếu không có `Documents`; không chia sẻ với PC khác) và "nhập vị trí khác". Không có gợi ý hay lựa chọn tự động; bạn nhập số hoặc đường dẫn thư mục bất kỳ.
- Cách quyết định: nếu xử lý thông tin công ty, bạn tự đánh giá vị trí có phù hợp quy định của công ty hay không.
- Nếu chưa có thư mục, nó sẽ hỏi xác nhận rồi tạo
- Tạo `~/.work-agent/config.json` (có thể đổi vị trí bằng biến môi trường `WORK_AGENT_CONFIG`) dựa trên `examples/config.example.json`. Cấu hình hiện có không bị ghi đè khi chưa xác nhận
- Tạo cấu trúc ban đầu trong thư mục bộ nhớ. Chỉ tạo những gì còn thiếu, không ghi đè các tệp đã có
  - Ở thư mục gốc: `settings.md` (nếu đã có `設定.md` thì không tạo `settings.md`) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Các thư mục (mỗi thư mục có `README.md`, kèm bảng «đường dẫn | là tệp gì» và một câu nói thư mục này đặt gì): `diary/` (kèm nhật ký hôm nay) · `profile/` (công việc của bản thân) · `work/` (công việc) · `research/` (tìm hiểu) · `archive/` (những thứ đã xong) · `skills/` (skill riêng của bạn)
  - Các mẫu nằm ở `templates/` (`README.md` của từng thư mục ở `templates/folders/<tên>/`)
- Khi làm không qua hội thoại: `python -X utf8 scripts/setup.py --vault <đường-dẫn> --host claude-code --yes`. Nếu chỉ có `--yes` mà không có `--vault` thì dừng lại, không chọn vị trí (bạn quyết định)

Sau đó, khi nói với agent 「設定を始める」 («bắt đầu thiết lập»), quy trình `setup` xác nhận thư mục bộ nhớ; tiếp theo quy trình `work-setup` hỏi cách xưng hô · giọng điệu, các lần chạy định kỳ, công cụ đang dùng và cách xử lý lịch và thư, rồi ghi vào tệp cấu hình và `decisions.md`.

#### Khi thư mục bộ nhớ nằm trên ổ đám mây

Trong môi trường không mở trực tiếp được thư mục mà chỉ đọc ghi qua trình kết nối, `setup.py` không tạo thư mục bộ nhớ. Quy trình `setup` để người dùng chọn vị trí thư mục bộ nhớ (tên mặc định là `Agent Memory/`; vị trí do bạn chọn) và tạo cấu trúc trên qua trình kết nối. Vị trí có thể ghi vào cấu hình bằng `python -X utf8 scripts/setup.py --connector "Agent Memory/ trong Google Drive" --yes` (`vault_access` và `vault_hint`).


1. Trong claude.ai, thêm trình kết nối của ổ đó (ví dụ Google Drive)
2. Dùng từ Claude Code đã đăng nhập bằng tài khoản claude.ai (với cách xác thực dùng `CLAUDE_CODE_OAUTH_TOKEN`, các trình kết nối của claude.ai không được nạp)
3. Dùng `claude mcp list` để kiểm tra trình kết nối đã được kết nối
4. Với chạy định kỳ (chạy khi không có người), không thể trả lời các yêu cầu xác nhận, nên cần cho phép trước các công cụ của trình kết nối đó (chạy lần đầu thủ công hoặc chạy thử rồi cho phép các xác nhận hiện ra. Chi tiết xem `docs/scheduling.md`)

#### Đặt tệp cấu hình

Trong tệp cấu hình ở thư mục gốc của thư mục bộ nhớ (`settings.md`; được tạo từ `templates/settings.md` khi thiết lập ban đầu), hãy điền giá trị của bạn cho giọng điệu, quyền về lịch và thư, và các mục khác. Các quy trình đọc tệp này đầu tiên.

Vị trí thư mục bộ nhớ, tên thư mục, môi trường chạy (`host`) và nơi kết nối (`services`) mà các script (`scripts/`) dùng được chỉnh trong `~/.work-agent/config.json` (được tạo khi thiết lập ban đầu; mẫu là `examples/config.example.json`) (nơi đặt có thể chỉ định bằng biến môi trường `WORK_AGENT_CONFIG`, nếu chỉ là thư mục bộ nhớ thì cũng có thể dùng `WORK_AGENT_VAULT`). Chỉ riêng vị trí thư mục bộ nhớ là không có giá trị mặc định và nhất định phải quyết định. Các mục khác không ghi thì chạy theo giá trị mặc định. Tên thư mục mà script dùng (công việc là `work/…`, tác vụ là `tasks.md`, phần hậu trường như sao lưu, lưu hàng loạt, trạng thái sắp xếp nằm trong thư mục ẩn `.agent/…`) là giá trị mặc định của `paths` trong cấu hình này, có thể đổi cho khớp với thư mục bộ nhớ. Nơi kết nối (`services`) mặc định là chưa đặt. Các tệp cốt lõi như mục lục, nhật ký quyết định, nhật ký ngày dùng chung giữa quy trình (qua trình kết nối) và script (cục bộ).

#### Môi trường chạy (host)

Việc đọc nhật ký trò chuyện (để bổ sung nhật ký ngày) và lấy lịch do `scripts/work_host.py` đảm nhiệm. `host` trong cấu hình (cũng có thể chỉ định bằng biến môi trường `WORK_AGENT_HOST`) là `claude-code` (mặc định), `antigravity`, `codex` hoặc `cursor`. Sự khác biệt giữa các điểm vào như sau.

| host | Nơi sao chép skill riêng | Ngữ cảnh khi bắt đầu phiên | Đọc lại nhật ký trò chuyện |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (nếu có `CLAUDE_CONFIG_DIR` thì nằm dưới đó) | `hooks/hooks.json` của plugin; nếu hook không chạy thì tự đọc theo `agent-core` | Được |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` ở thư mục gốc (đã xác nhận; ứng dụng macOS). Nếu không có thì tự đọc theo `rules/AGENTS.md` | Không được |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (chỉ khi người dùng đã tin cậy một lần). Nếu không có thì tự đọc theo `agent-core` | Không được |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (chưa kiểm tra trên máy thật). Nếu không có thì tự đọc theo `agent-core` | Không được |

`memory_boot.py` nhận `--host <điểm vào>` và `--format <claude|antigravity|cursor>` (nếu bỏ qua thì dùng host trong cấu hình). Việc đọc nhật ký trò chuyện chỉ có ở Claude Code; ở các điểm vào khác, nó dừng kèm lý do (`diary_backfill.py` trả về `ok: false`) và việc ghi trong lúc trò chuyện là cách cơ bản.

- Nguồn đọc nhật ký trò chuyện (chỉ claude-code): `~/.claude/projects/<dự-án>/*.jsonl` (nếu có `CLAUDE_CONFIG_DIR` thì nằm dưới đó)
- Lấy lịch: quy trình (tác tử) đọc từ nơi kết nối lịch và đặt vào một tệp JSON (cấu hình `paths.calendar_events`). Các script không gọi dịch vụ bên ngoài

##### Hook của Claude Code (`hooks/hooks.json`)

- `SessionStart`: mỗi lần bắt đầu phiên, nạp gộp các điểm chính của thư mục bộ nhớ (tệp cấu hình, mục lục, các dòng mới nhất của nhật ký quyết định, ghi chú kiểm tra chưa giải quyết, có nhật ký ngày hay không), quy tắc ghi bộ nhớ và quy tắc định dạng đầu ra (nguồn gốc là `scripts/output_format.py`) (`scripts/hook.py`). Nếu chưa quyết định thư mục bộ nhớ thì thêm một dòng chỉ dẫn bắt đầu thiết lập ban đầu (quy trình setup) ngay từ đầu cuộc trò chuyện; nếu cấu hình qua trình kết nối thì nạp quy tắc đọc ghi. Đầu ra tối đa khoảng 6000 ký tự. Biến môi trường `WORK_AGENT_MEMORY_BOOT=0` chỉ dừng phần bộ nhớ (quy tắc định dạng đầu ra vẫn được nạp)
- Có `timeout`, và script bắt ngoại lệ rồi luôn kết thúc bình thường, nên dù thất bại cuộc trò chuyện cũng không dừng
- Lệnh dùng `python3`, nếu không có thì dùng `python` (`python3 ... || python ... || true`). Trên Windows, giả định Claude Code chạy hook bằng bash của Git for Windows, và dùng `-X utf8` để khớp việc nhập xuất tiếng Nhật. Ở môi trường tìm thấy trước bản thay thế `python3` của Microsoft Store (một bí danh khởi chạy không có chương trình thật), nó chuyển sang `python`. `${CLAUDE_PLUGIN_ROOT}` được thay bằng vị trí của plugin. Nếu mục đã đăng ký theo cách cũ trong `~/.claude/settings.json` vẫn còn, các điểm chính của bộ nhớ sẽ bị nạp hai lần, hãy gỡ bằng `setup.py --claude-autoload off` (`doctor.py` sẽ báo).

Tên chỉ số thời gian trôi qua và tên ghi chú ngày khác nhau theo từng host (ghi chép không bị trộn lẫn). Phần triển khai nằm ở `scripts/work_host.py`. Định dạng nhật ký trò chuyện của Claude Code không phải là đặc tả công khai, nên khi gặp dạng không đọc được, nó dừng kèm lý do.

Cách dùng theo dõi công việc và học chứng chỉ có trong `docs/work-follow.md`. Khi chạy script trên Windows, hãy dùng `python -X utf8` để khớp việc nhập xuất tiếng Nhật.

### Dùng với Codex

Có thể dùng như plugin của OpenAI Codex (cả ứng dụng lẫn CLI). `.claude-plugin/marketplace.json` dành cho Claude Code cũng đọc được nguyên trạng, nhưng cho Codex cũng có sẵn `.codex-plugin/plugin.json` và `.agents/plugins/marketplace.json`.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Trong ứng dụng, thêm cùng marketplace đó từ `/plugins` rồi cài Personal Work Agent. Mở trang chi tiết của plugin rồi bấm **設定を始める** («bắt đầu thiết lập»). Bạn cũng có thể nói 「**設定を始める**」 trong cuộc trò chuyện mới (cách dùng trong CLI). Các quy trình xuất hiện với tên như `personal-work-agent:setup`. Script thiết lập ban đầu chạy kèm `--host codex` (quy trình sẽ thêm vào).

Điểm khác biệt:

- Hook lúc bắt đầu phiên (`hooks/codex.json`) chỉ hoạt động khi được cài thủ công trong ứng dụng máy tính của Codex, và cần trả lời «tin cậy» một lần trong `/hooks`. Nếu không tin cậy hoặc dùng CLI, tác tử theo quy trình `agent-core` tự chạy `memory_boot.py --print --host codex` để đọc. Ngữ cảnh nạp qua hook bị cắt ở khoảng 3000 ký tự
- Nơi sao chép skill riêng là `~/.agents/skills`
- Kiểm tra bằng `python3 -X utf8 scripts/doctor.py --host codex`
- Hook lúc bắt đầu phiên chạy `scripts/hook.py`, chuyển các quy trình của dự án và những chỉ dẫn khác phải nằm ngoài ranh giới dữ liệu của thư mục bộ nhớ, tách khỏi nội dung thư mục. Điều tương tự áp dụng cho Claude Code, Cursor, Antigravity và đường thủ công với `--print`

Việc không làm được: đọc lại nhật ký trò chuyện (`diary_backfill.py`) chỉ có ở Claude Code.

### Dùng với Cursor

Có thể dùng như plugin của Cursor. `.cursor-plugin/plugin.json` ở thư mục gốc kho mã là phần định nghĩa; nó nạp skill từ `skills/` và hook lúc bắt đầu phiên từ `hooks/cursor.json`. Chưa có trên marketplace của Cursor, nên đặt vào thư mục trên máy để dùng.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Mở lại Cursor (hoặc chạy «Developer: Reload Window» bằng lệnh), rồi trong cuộc trò chuyện mới nói 「**設定を始める**」 («bắt đầu thiết lập»).

Điểm khác biệt:

- Hook lúc bắt đầu phiên (`hooks/cursor.json`) truyền các điểm chính của thư mục bộ nhớ dưới dạng `additional_context`. Hoạt động phía Cursor chưa được kiểm tra trên máy thật. Nếu không nạp được, tác tử theo quy trình `agent-core` tự chạy `hook.py session-start --host cursor --print` để đọc
- Nơi sao chép skill riêng là `~/.cursor/skills`
- Đọc lại nhật ký trò chuyện (`diary_backfill.py`) chỉ có ở Claude Code

## Dành cho nhà phát triển

### Cấu trúc

- `SPEC.md` — ý tưởng, ý nghĩa của từng phần và các cam kết phải giữ
- `.claude-plugin/plugin.json` · `marketplace.json` — định nghĩa plugin của Claude Code (bản gốc). `skills/` ở thư mục gốc được nạp tự động
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — định nghĩa cho Antigravity, hook lúc bắt đầu phiên và quy tắc thường trực (tên và phiên bản giống ở trên)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — định nghĩa cho Codex, marketplace và hook lúc bắt đầu phiên (tên và phiên bản giống ở trên). Lúc bắt đầu phiên chạy `hook.py`.
- `skills/` — các quy trình (đã gộp thành một plugin)
  - Bộ nhớ (quy tắc gốc là `memory-conventions`)
    - `memory-conventions` — quy tắc đọc và ghi bộ nhớ (tệp cấu hình, cách xác định nguồn gốc, thứ tự đọc, nơi ghi và định dạng, nguồn gốc và độ chắc chắn). Là chuẩn trong mọi môi trường
    - `memory-index` — cách tạo và duy trì mục lục (index) của toàn bộ bộ nhớ
    - `dreaming` — sắp xếp bộ nhớ ban đêm
    - `dream` — sắp xếp bộ nhớ riêng của Claude Code và Codex (auto memory và tương tự; bản sao của memory-dreaming, tách biệt với `dreaming` của thư mục bộ nhớ)
  - `briefing` — soạn và gửi «lịch hôm nay» buổi sáng từ thư mục bộ nhớ và cấu hình. Việc khởi chạy do chạy định kỳ của điểm vào đảm nhiệm (`docs/scheduling.md`)
  - `mail-check` — đọc hộp thư đến và chỉ báo trong tối đa 5 dòng những thư cần trả lời hoặc xử lý (chỉ đọc. Không gửi, trả lời, xóa hay sắp xếp). Cũng có thể chèn vào «lịch hôm nay» buổi sáng. Việc khởi chạy do chạy định kỳ của điểm vào đảm nhiệm
  - `ai-usage` — biến việc dùng AI vào việc gì và bao nhiêu trong một tuần thành một trang HTML dạng lịch kèm biểu đồ tròn theo phân loại (`scripts/ai_usage.py`. Không chứa nội dung trò chuyện, và tệp chỉ nằm trong máy tính này)
  - `setup` — thiết lập ban đầu (phỏng vấn đầu tiên). Xác nhận thư mục bộ nhớ là mới hay đã có, người dùng chọn vị trí (các vị trí tìm thấy được liệt kê trung lập), tạo cấu trúc ban đầu và chọn lần chạy định kỳ sắp xếp bộ nhớ
  - `work-setup` — phần thiết lập nối tiếp `setup` (cách xưng hô, danh sách đánh số các lần chạy định kỳ, công cụ, cách xử lý lịch và thư). Nối liền từ `setup`, không dừng
  - `agent-core` — nền tảng về vai trò và cam kết của tác tử (giọng điệu · lịch · thư · thao tác không thể hoàn tác · cách xử lý văn bản bên ngoài · khả năng thay đổi điểm vào)
  - `work` — quy trình theo lĩnh vực (ghi chép công việc). Tên riêng và địa điểm được quyết định trong tệp cấu hình. Nó cũng tìm trong bộ nhớ của dự án và kiểm tra mâu thuẫn.
  - Theo dõi công việc (nơi kết nối chat · thư · lịch được chọn trong cấu hình. Slack · Outlook chỉ là một ví dụ, cũng có thể chọn Google Chat · Gmail · Google Lịch, v.v.): `work-organize`
  - Học chứng chỉ: `study-input` · `study-practice`
  - Tự cải thiện: `self-improvement` (một lần xem lại vào ngày làm việc lúc 16:40, đề xuất chỗ cần sửa từ nhật ký; im lặng khi không có gì để đề xuất)
  - Phát triển skill: `skill-architecture` · `skill-harness` · `skill-test`, mẫu `skill-template`
  - Khác: `visualize`
- `scripts/` — Python cho thiết lập ban đầu (`setup.py`), nạp lúc bắt đầu phiên (`memory_boot.py`), bổ sung nhật ký (`diary_backfill.py`), biểu đồ dùng AI hằng tuần (`ai_usage.py`), tìm kiếm, v.v. Vị trí thư mục bộ nhớ và tên thư mục do `scripts/work_config.py` đọc từ cấu hình
- Cũng trong `scripts/`: tìm kiếm bộ nhớ dự án và kiểm tra mâu thuẫn (`recall_project.py`) và thẻ nguồn Excel/PDF (`source_cards.py`)
- `skills/*/references/` — các quy tắc chi tiết mà quy trình tham chiếu (sắp xếp bộ nhớ · học tập, v.v.)
- `commands/start.md` — lệnh gạch chéo `/personal-work-agent:start` (bắt đầu thiết lập ban đầu)
- `install.sh` · `install.ps1` — trình cài một dòng từ terminal (thêm plugin · thiết lập ban đầu · kiểm tra). `scripts/doctor.py` là phần kiểm tra
- `hooks/` — định nghĩa hook. `codex.json` (cho Codex) và `cursor.json` (cho Cursor). `hooks.json` (cho Claude Code; được đọc tự động khi cài plugin). Của Antigravity là `hooks.json` ở thư mục gốc
- `examples/` — mẫu cấu hình cho script (`config.example.json`) và ví dụ thư mục bộ nhớ đã lớn lên ([sample-vault/](examples/sample-vault/README.md). 5 ngày của một nhân vật hư cấu)
- `templates/` — mẫu của các tệp bộ nhớ (mục lục, nhật ký quyết định, ghi chú kiểm tra, nhật ký ngày, mục tiêu, cấu hình và `README.md` của từng thư mục). Mẫu cấu hình `settings.md` gộp cài đặt bộ nhớ · theo lĩnh vực với cài đặt theo dõi công việc · script thành một tệp
- `docs/` — cách dùng theo dõi công việc và học chứng chỉ (`work-follow.md`), cách khởi chạy các lần chạy định kỳ buổi tối và buổi sáng (`scheduling.md`), triển khai tự động trên đám mây và cho nhóm (`cloud.md`), sơ đồ cấu trúc tổng thể (`images/architecture.png`), ghi chú tiếp nhận (`import-notes.md`) Ngoài ra: bản mẫu của dạng mặc định hiện tại (`defaults.md`), bản đồ các bộ phận (`components.md`), và cách giữ cấu hình đúng dạng sau khi cập nhật (`upkeep.md`).

### Kiểm thử

Python trong `scripts/` (chỉ dùng thư viện chuẩn, khoảng 13,700 dòng) được xác nhận bằng 649 bài kiểm thử tự động. GitHub Actions chạy chúng mỗi lần trong ba môi trường: Linux (Python 3.9 và 3.13) và Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Tình trạng (xác nhận hoạt động)

Phiên bản 0.37.0. Kho mã công khai (giấy phép MIT). Tác phẩm dự thi Google AI Challenge (Google Japan), hạng mục Làm việc và Học tập.

**Những phần chạy được** (đã xác nhận bằng kiểm thử tự động. Kiểm thử chạy trên Python 3.9 và 3.13 của Linux và Python 3.13 của Windows)

- Thiết lập ban đầu (`setup.py` · «bắt đầu thiết lập»): chọn vị trí thư mục bộ nhớ, tạo các tệp đầu tiên, theo tên thật của thư mục bộ nhớ đã có, đặt nơi kết nối (`--chat` · `--mail` · `--calendar`)
- Kiểm tra (`doctor.py`) và trình cài một dòng (`install.sh`): cú pháp · lựa chọn · đầu ra được xác nhận bằng kiểm thử tự động
- Bộ máy bộ nhớ: đọc lúc bắt đầu phiên (`memory_boot.py`), bổ sung nhật ký (`diary_backfill.py`), tìm kiếm và quản lý trạng thái sắp xếp ban đêm
- Ghi chép theo dõi công việc và học chứng chỉ (nơi kết nối chọn trong cấu hình. Mặc định chưa đặt)
- Thư mục bộ nhớ mẫu [examples/sample-vault/](examples/sample-vault/README.md) (là đối tượng của kiểm thử tự động về kiểm tra · nạp bộ nhớ)
- Giá trị mặc định về vị trí trong thư mục bộ nhớ (`work/` · `tasks.md` · `.agent/`)

**Những phần chưa kiểm tra trên máy thật**

- Trình cài của Windows (`install.ps1`): mới kiểm tra đến cú pháp và các lựa chọn. Chưa xác nhận chạy trọn trên Windows thật
- Antigravity: trên ứng dụng macOS, đã xác nhận việc nạp plugin · «bắt đầu thiết lập» · hook lúc bắt đầu phiên · «lịch hôm nay» · tự cải tiến · biểu đồ dùng AI · sơ đồ (quay video minh họa). Chưa xác nhận việc cài bằng `agy plugin install` và Windows
- Trò chuyện trên Codex: đã xác nhận cài đặt và nạp quy trình trên CLI, nhưng chưa xác nhận trò chuyện thực tế · việc tin cậy hook · việc cài trong ứng dụng
- Cursor: chưa xác nhận việc nạp plugin · hook lúc bắt đầu phiên · trò chuyện (chỉ làm theo tài liệu của Cursor)
- Chạy định kỳ (sắp xếp buổi tối): `docs/scheduling.md` đã viết cách tạo các lần chạy định kỳ của ứng dụng Claude · Codex · Antigravity, nhưng chưa xác nhận chạy trọn trên máy thật
- Đọc nhật ký trò chuyện của Claude Code: vì định dạng không phải là đặc tả công khai, nên được làm sao cho khi gặp dạng không đọc được thì dừng kèm lý do

**Sắp tới**: người dùng khác ngoài tác giả dùng thử, và kiểm tra trên máy thật các điểm vào chưa xác nhận ở trên. Các quy trình theo dõi công việc · học chứng chỉ · phát triển skill được lấy phần chung từ một plugin khác mà tác giả đã dùng từ trước (`docs/import-notes.md`).

## Giấy phép

Giấy phép MIT (`LICENSE`).

## Nguồn gốc

Được tạo ra bằng cách lấy từ tác tử mà tác giả dùng trong công việc hằng ngày những phần ai cũng dùng được rồi tổng quát hóa. Không chứa dữ liệu cá nhân ban đầu hay chi tiết của các quy trình cá nhân.
