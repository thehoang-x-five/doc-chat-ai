## 2.9. Phân biệt vòng lặp tác tử, tác tử phụ và nhóm tác tử

Một vòng lặp tác tử là đơn vị ra quyết định trong một phiên làm việc. Từ mục tiêu, ngữ cảnh và kết quả công cụ đã có, tác tử chọn hành động tiếp theo, quan sát kết quả và quyết định tiếp tục hay kết thúc. Vòng lặp không đồng nghĩa với việc gọi lại mô hình vô hạn: mỗi bước chịu giới hạn quyền, số lần gọi công cụ, token, thời gian và điều kiện dừng. Quyền tự chủ trong đề tài được hiểu là quyền lựa chọn hành động trong miền cho phép, không phải quyền tự mở rộng công cụ hoặc truy cập dữ liệu ngoài phạm vi.

Tác tử phụ mô tả quan hệ ủy nhiệm giữa một tác tử gọi và tác tử nhận việc. Một phần việc được giao cùng đầu vào và yêu cầu đầu ra; tác tử nhận việc có thể có ngữ cảnh riêng rồi trả kết quả về bên gọi. Ngược lại, nhóm tác tử có thêm trạng thái công việc chung, quan hệ phụ thuộc và kênh trao đổi giữa các thành viên. Các thành viên không chỉ là những đoạn văn được một mô hình đóng vai: mỗi thành viên có phiên thực thi, mô hình, lịch sử hành động và tập công cụ riêng.

TheDocAI phân biệt nhóm tác tử do người dùng cấu hình với bốn vai trò xử lý nội bộ của quy trình hỏi đáp. Coordinator, Evidence, Critic và Learning Decision là các trách nhiệm trong chuỗi lập kế hoạch, thu thập căn cứ, kiểm chứng và tư vấn học tập. Một nhóm do người dùng tạo có thể gồm trưởng nhóm, chuyên viên phân tích và người kiểm tra; các thành viên đó sử dụng cùng các dịch vụ bằng chứng và kiểm chứng nhưng không bị đồng nhất với bốn vai trò nội bộ.

Sự phân biệt này quyết định cách đánh giá. Chất lượng của nhóm phải được đo bằng mức hoàn thành nhiệm vụ, chất lượng kết quả từng việc và bản tổng hợp cuối trong tổng ngân sách xác định. Việc có nhiều tác tử hoạt động hoặc có trao đổi giữa các thành viên chỉ chứng minh cơ chế phối hợp tồn tại, chưa chứng minh phối hợp hiệu quả hơn một tác tử.

## 3.7. Tiêu chí đánh giá chức năng và kiến trúc

Các tiêu chí chức năng tập trung vào tính nhất quán từ yêu cầu đến kết quả lưu trữ. Một câu trả lời cần thuộc đúng người dùng, không gian làm việc và nhánh hội thoại; các trích dẫn phải mở được nguồn tương ứng. Khi người dùng dừng hoặc chỉnh sửa câu hỏi, kết quả đến muộn không được ghi đè nhánh đang sử dụng. Tệp được tạo phải gắn với hội thoại và nguồn sinh ra nó, đồng thời được kiểm quyền khi xem hoặc tải.

Đối với nhóm tác tử, hệ thống phải thể hiện người giao, người nhận, nội dung công việc, phụ thuộc và kết quả. Một công việc không được ghi hoàn tất chỉ vì đã được xếp hàng hoặc đã kết thúc lời gọi mô hình. Trạng thái kết thúc của yêu cầu chung phải phân biệt đã trả lời, cần tiếp tục, bị hủy và lỗi thực thi. Đối với Sổ tay, nội dung trang và lịch sử trao đổi phải thuộc đúng trang và đúng người dùng; thao tác chèn nội dung phải phát hiện trang đã thay đổi.

Đánh giá chất lượng AI được tách khỏi các điều kiện kỹ thuật trên. Một giao dịch lưu thành công không chứng minh câu trả lời đúng; nhiều kiểm thử tự động đạt không thay thế đối sánh, loại bỏ thành phần hoặc đánh giá độc lập. Phạm vi thực nghiệm và mức kết luận tương ứng được trình bày trong Chương 6.

## 4.1. Kiến trúc tổng thể và ba trọng tâm

TheDocAI được tổ chức thành giao diện web, API, các bộ thực thi theo loại tương tác và các dịch vụ dùng chung. Giao diện React/TypeScript giao tiếp FastAPI qua HTTP và SSE. Các dịch vụ bằng chứng, ngữ cảnh, mô hình, ngân sách và kiểm quyền được tái sử dụng, trong khi dữ liệu của người dùng, hội thoại, Agent và trang Sổ tay được xác định theo phạm vi riêng.

Lớp thực thi có ba cấu trúc khác nhau. Chat có thể dùng trả lời trực tiếp, RAG hoặc workflow nhiều bước. Agent riêng và nhóm dùng vòng lặp hành động của từng tác tử; nhóm bổ sung bảng nhiệm vụ và bộ lập lịch. Trợ lý Sổ tay dùng ngữ cảnh theo trang và luồng trao đổi, còn tác vụ tạo sản phẩm học tập có hàng đợi riêng. Dùng chung dịch vụ không có nghĩa mọi yêu cầu chạy cùng một đồ thị hoặc chia sẻ toàn bộ lịch sử.

Ba trọng tâm của đề tài được liên kết bằng thông tin có xuất xứ: học liệu đa phương thức cung cấp căn cứ; cơ chế tác tử thực hiện phân tích và phối hợp; hồ sơ học tập cung cấp quan sát cho đề xuất cá nhân. Kiểm chứng và công bố tạo ranh giới giữa kết quả trung gian với nội dung người dùng nhận được. Hạ tầng lưu trữ, hàng đợi và giao diện hỗ trợ chuỗi xử lý này nhưng không tự trở thành đóng góp thuật toán.

![Kiến trúc tổng thể và các bộ thực thi của TheDocAI](assets/diagram_01_system.png)

## 4.4. Phân tuyến thực thi và chính sách Chat

Chat là điểm tương tác thống nhất, tiếp nhận câu hỏi, lựa chọn học liệu, mô hình và ảnh đính kèm. Máy chủ xác thực phiên, kiểm quyền không gian làm việc và hội thoại, sau đó giành quyền xử lý lượt ghi. Cơ chế chống trùng bảo vệ thao tác gửi lại do mạng, còn khóa hội thoại ngăn hai thao tác gửi hoặc chỉnh sửa cùng thay đổi một nhánh tại cùng thời điểm.

Phân tuyến thực thi và lựa chọn mô hình là hai quyết định khác nhau. Bộ phân tuyến xác định yêu cầu cần hội thoại thông thường, truy hồi một bước hay quy trình nhiều bước. Bộ quản lý mô hình xác định nhà cung cấp, tài khoản và mô hình được phép gọi. Người dùng chọn một Agent hoặc một nhóm thì yêu cầu được chuyển đến bộ thực thi tác tử độc lập, thay vì ép đi qua đồ thị quy trình cố định của Chat.

:::table Các đường thực thi và trách nhiệm chính
| Đường xử lý | Điều kiện sử dụng | Cơ chế chính | Điều kiện công bố |
|---|---|---|---|
| Hội thoại thông thường | Xã giao, tư vấn chung hoặc tác vụ trực tiếp phù hợp | Ngữ cảnh hội thoại và công cụ được phép | An toàn đầu ra; không gán nguồn học liệu giả |
| Hỏi đáp theo học liệu | Cần dữ kiện trong nguồn có quyền | Truy hồi, soạn đáp án, kiểm bằng chứng và trích dẫn | Nhận định phù hợp bằng chứng; nêu phần chưa xác định |
| Quy trình nhiều bước | Cần tổng hợp, kiểm tra hoặc quyết định học tập có điều kiện | Kế hoạch có kiểu và đồ thị phụ thuộc hữu hạn | Kết quả các bước hợp lệ và kiểm chứng trước công bố |
| Agent riêng hoặc nhóm | Hội thoại đã gắn tác tử theo cấu hình | Vòng lặp lựa chọn hành động của từng tác tử | Quyền, bằng chứng, ngân sách và trạng thái chung còn hợp lệ |

Ngữ cảnh và bằng chứng được quản lý riêng. Lịch sử, tóm tắt và ký ức giúp giải nghĩa yêu cầu nhưng không mặc nhiên chứng minh dữ kiện về học liệu. Các đoạn trích, bảng và ảnh dùng làm căn cứ phải giữ định danh nguồn cùng vị trí. Khi yêu cầu vừa có dữ kiện xác minh được vừa có phần chưa đủ nguồn, hệ thống giữ phần được hỗ trợ và nêu giới hạn cụ thể, thay vì suy đoán dữ kiện còn thiếu.

Nội dung truyền theo luồng được phân biệt với kết quả đã lưu. Giao diện có thể hiển thị tiến trình hoặc bản nháp, nhưng trạng thái cuối cần dựa trên sự kiện xác nhận và lịch sử máy chủ. Sau tải lại, kết quả được dựng từ dữ liệu đã lưu. Thông báo hết ngân sách không được trình bày như một đáp án hoàn tất nhiệm vụ.

![Luồng tiếp nhận, phân tuyến và công bố kết quả Chat](assets/diagram_02_chat.png)

## 4.14. Kiến trúc Agent riêng và nhóm Agent

### 4.14.1. Danh tính, cấu hình và phiên thực thi

Agent riêng là trợ lý có định danh, chỉ dẫn, mô hình, kỹ năng, quyền công cụ và bộ nhớ theo phạm vi. Cấu hình được quản lý theo phiên bản. Khi nhận yêu cầu, máy chủ xác định phiên bản áp dụng cùng danh sách nguồn có quyền, thay vì cho phép mô hình tự khai báo quyền từ nội dung hội thoại. Thay đổi cấu hình hoặc tư cách thành viên trong lúc chạy được phát hiện trước các hành động tiếp theo và trước khi công bố.

Một lượt yêu cầu có bản ghi thực thi gốc. Mỗi tác tử tham gia có bản ghi hoạt động riêng, gắn với lượt gốc nhưng không dùng chung đối tượng lịch sử có thể bị ghi đồng thời. Đối với Agent riêng, chính tác tử nhận yêu cầu quyết định công cụ nào cần gọi; không có trưởng nhóm đứng trước quyết định từng thao tác. Khi hoạt động trong nhóm, tác tử giữ danh tính và quyền của mình, đồng thời nhận mục tiêu công việc được giao.

Kỹ năng là nội dung hướng dẫn phương pháp: cách phân tích, khuôn đầu ra và tiêu chí tự kiểm. Kỹ năng không cấp thêm quyền công cụ. Một hướng dẫn yêu cầu đọc tệp không thể làm tác tử đọc được tệp ngoài phạm vi; tên công cụ xuất hiện trong lời nhắc cũng không tạo quyền thực thi. Ranh giới này cho phép tái sử dụng kỹ năng mà không đồng nhất chỉ dẫn với cơ chế bảo mật.

![Vòng lặp độc lập của Agent riêng](assets/diagram_03_personal.png)

### 4.14.2. Một chu kỳ lựa chọn hành động

Ở đầu chu kỳ, tác tử nhận nhiệm vụ, mục tiêu gốc, ngữ cảnh hợp lệ, kết quả công cụ trước đó và hạn mức còn lại. Mô hình trả về một hành động có cấu trúc. Bộ thực thi kiểm tra loại hành động, tham số và quyền; chỉ hành động hợp lệ mới được chuyển đến công cụ. Kết quả công cụ được chuẩn hóa và bổ sung vào lịch sử riêng, sau đó tác tử quyết định bước tiếp theo.

Một chu kỳ điển hình gồm đọc yêu cầu, tìm nguồn, đọc đoạn trích hoặc ảnh cần thiết, kiểm tra thông tin còn thiếu và soạn kết quả. Mô hình có thể kết thúc sớm khi đủ dữ liệu hoặc hỏi làm rõ khi đầu vào chưa xác định. Hệ thống không yêu cầu mọi tác tử phải gọi mọi công cụ hay phải dùng hết số bước cho phép. Lựa chọn hành động là động, nhưng tập hành động và điều kiện phát hành do máy chủ kiểm soát.

Các công cụ đọc nguồn trả về bằng chứng có xuất xứ. Công cụ tạo sản phẩm có quy trình chuẩn bị, kiểm tra và lưu riêng. Kết quả công cụ lỗi được giữ như trạng thái cần xử lý, không tự biến thành bằng chứng cho câu trả lời. Khi hết thời gian, token hoặc quyền bị thu hồi, vòng lặp dừng theo trạng thái tương ứng.

### 4.14.3. Trưởng nhóm nhận yêu cầu và lập công việc

Trong hội thoại nhóm thông thường, trưởng nhóm nhận yêu cầu trước. Nó xác định mục tiêu, các phần việc cần thực hiện và đầu ra mong đợi. Trưởng nhóm có thể tự đọc nguồn để làm rõ nhiệm vụ, trả lời trực tiếp nếu không cần chia việc hoặc tạo nhiều công việc. Nếu người dùng chỉ đích danh thành viên hợp lệ, thành viên đó có thể nhận yêu cầu trực tiếp; không phải mọi tin nhắn đều bắt buộc mở đầu bằng một kế hoạch phân công của trưởng nhóm.

Một công việc chứa khóa nhận diện, tiêu đề, mô tả nhiệm vụ, đầu ra mong đợi, người nhận và các công việc phụ thuộc. Khi nhận kế hoạch, máy chủ kiểm tra khóa trùng, người nhận không hợp lệ, phụ thuộc không tồn tại, chu trình và giới hạn giao việc. Kế hoạch không hợp lệ bị từ chối trước khi khởi động thành viên. Các yêu cầu mô tả chung trong văn bản không thay thế bản ghi công việc có cấu trúc.

Ví dụ, yêu cầu phân tích đặc tả thư viện có thể được tách thành ba việc: chuyên viên yêu cầu xác định quy tắc mượn; chuyên viên dữ liệu đối chiếu quan hệ bản sao và phiếu mượn; người kiểm tra đánh giá các trường hợp biên sau khi nhận hai kết quả trước. Ví dụ này mô tả cấu trúc phân công, không hàm ý ba việc luôn hoàn thành trong mọi ngân sách.

### 4.14.4. Bảng nhiệm vụ chung và cơ chế lập lịch

Bảng nhiệm vụ là trạng thái nghiệp vụ dùng chung. Một công việc có thể chờ, đang thực hiện, hoàn tất, lỗi hoặc được hoãn theo vòng đời lượt chạy. Mỗi lần nhận việc tạo một lần thực hiện, gắn tác tử, thời hạn và quyền giữ xử lý. Cơ sở dữ liệu bảo vệ điều kiện một công việc chỉ có tối đa một lần thực hiện đang hoạt động.

Bộ lập lịch chỉ giao công việc khi các phụ thuộc đã hoàn tất, thành viên phù hợp đang rảnh và ngân sách đủ. Một thành viên không đồng thời nhận hai công việc. Việc chỉ định người nhận khiến công việc phải chờ đúng thành viên; việc không chỉ định cho phép bộ lập lịch chọn thành viên rảnh phù hợp. Số nhánh đồng thời không cố định là hai và cũng không mặc nhiên bằng toàn bộ số thành viên.

Khi một công việc hoàn tất, các phụ thuộc đủ điều kiện có thể được mở ngay, không phải đợi mọi công việc cùng đợt kết thúc. Cách lập lịch theo kết quả đến trước làm giảm hàng rào chờ không cần thiết. Nó vẫn chịu giới hạn số lần giao việc và ngân sách chung; không tạo một chuỗi tác tử nền không có điểm dừng.

:::table Minh họa thứ tự công việc có phụ thuộc
| Thời điểm logic | Trưởng nhóm | Thành viên phân tích | Thành viên dữ liệu | Bộ lập lịch |
|---|---|---|---|---|
| Bắt đầu | Xác định mục tiêu và tạo công việc | Chưa nhận | Chưa nhận | Kiểm kế hoạch và hạn mức |
| Hai việc độc lập sẵn sàng | Theo dõi hoặc đọc nguồn cần thiết | Phân tích quy tắc | Đối chiếu mô hình dữ liệu | Nhận quyền thực hiện riêng |
| Việc phân tích hoàn tất | Nhận kết quả công khai | Có thể nhận việc tiếp | Tiếp tục công việc đang giữ | Mở phụ thuộc đã đủ điều kiện |
| Các kết quả cần thiết đã có | Kiểm thiếu sót và tổng hợp | Trả kết quả được giao | Trả kết quả được giao | Không còn công việc bắt buộc đang chạy |
| Kết thúc | Công bố đáp án hoặc giới hạn rõ ràng | Không tự phát sinh lượt mới | Không tự phát sinh lượt mới | Đóng trạng thái theo kết quả thực |

### 4.14.5. Thành viên tự thực hiện và trả kết quả

Mỗi thành viên chạy vòng lặp công cụ của chính mình. Nó đọc nhiệm vụ, kết quả phụ thuộc đã công bố, các nguồn được phép và thông điệp liên quan, rồi tự chọn cách thực hiện. Trưởng nhóm không cần duyệt từng truy vấn hoặc từng đoạn đọc của thành viên. Mức độc lập này khác việc trưởng nhóm gọi một công cụ và tự soạn mọi vai trò trong cùng câu trả lời.

Kết quả được gắn đúng công việc và danh tính người thực hiện. Bằng chứng và trích dẫn tiếp tục qua chính sách kiểm tra; phản hồi không được xem là kết quả của công việc khác chỉ vì nội dung gần giống. Bản ghi kết quả, trạng thái hoàn tất và sự kiện công khai được lưu theo ranh giới giao dịch. Phụ thuộc không được mở từ một thông báo tiến trình đơn thuần.

Thành viên chỉ trả phần việc được giao, các căn cứ và giới hạn liên quan. Nó không tự tạo nhóm con hoặc phân việc tiếp cho một cây tác tử mới. Các tác tử có thể hỏi hoặc cung cấp thông tin cho nhau qua hộp thư công khai; mỗi thông điệp có người gửi và người nhận xác định. Cú pháp nhắc tên giúp người dùng theo dõi giao tiếp, không cấp quyền truy cập dữ liệu của người được nhắc.

### 4.14.6. Phạm vi chia sẻ và bộ nhớ

Ngữ cảnh nhóm gồm yêu cầu công khai, phân công, kết quả đã công bố và trao đổi cùng hội thoại. Lịch sử hành động riêng, tham số công cụ riêng và bộ nhớ cá nhân của thành viên không tự động được hợp nhất. Quyền đọc học liệu tiếp tục được kiểm theo người dùng và tác tử đang thực thi; nhóm không tạo phép hợp mọi quyền của các thành viên.

Bộ nhớ nhóm lưu các nội dung được xác nhận trong phạm vi nhóm; bộ nhớ Agent riêng thuộc phạm vi tác tử tương ứng. Các thao tác thêm hoặc hợp nhất ký ức cần điều kiện xác nhận và có lịch sử thay đổi. Tóm tắt hội thoại, ký ức và kết quả công khai hỗ trợ tiếp nối, nhưng dữ kiện factual vẫn phải được đối chiếu bằng chứng còn hiệu lực khi yêu cầu đòi hỏi nguồn.

### 4.14.7. Ngân sách chung và tổng hợp của trưởng nhóm

Lượt gốc có ngân sách chung, mặc định 32.000 token đầu vào, 10.000 token đầu ra, tám bước, tám lần gọi công cụ và thời hạn 240 giây. Các giới hạn có thể được ràng buộc thêm theo yêu cầu và cấu hình hợp lệ. Từng thành viên nhận phần dự trù riêng; phần đã dành cho thành viên khác không được cấp lại. Chi phí đọc nguồn, chọn hành động và kiểm chứng đều được tính, không chỉ chi phí sinh đáp án cuối.

Trước khi khởi động thành viên, bộ lập lịch dự trù kích thước ngữ cảnh và giữ phần ngân sách cho trưởng nhóm tổng hợp. Khi công việc kết thúc, phần chưa sử dụng được đối chiếu và hoàn lại trong lượt chung. Tuy vậy, số liệu sử dụng thực tế của nhà cung cấp có thể khác ước lượng; cơ chế dự trù không bảo đảm mọi kế hoạch dài đều hoàn thành.

Trưởng nhóm nhận kết quả đã được kiểm tra, xem phần còn thiếu và tổng hợp theo mục tiêu ban đầu. Nó không cần làm lại từng công việc của thành viên, nhưng vẫn chịu trách nhiệm về tính nhất quán của bản tổng hợp và việc nêu giới hạn. Không được công bố một đáp án hoàn tất trong khi các công việc bắt buộc còn chờ hoặc đang chạy. Nếu ngân sách không đủ, hệ thống phân biệt bàn giao phần đã có với hoàn tất toàn bộ yêu cầu.

![Phân công, thực thi độc lập và tổng hợp của nhóm Agent](assets/diagram_04_team.png)

### 4.14.8. Cách quan sát nhiệm vụ trên giao diện

Tab Nhiệm vụ nằm trong hồ sơ nhóm. Người dùng chọn lượt yêu cầu để xem mục tiêu, người điều phối, các phân công, người nhận, phụ thuộc, tiến trình và kết quả. Dữ liệu được dựng từ trạng thái cùng các thông điệp công khai đã lưu, không phải bản mô tả riêng do giao diện suy đoán.

Trạng thái lịch sử phải phản ánh kết thúc thực tế: công việc đã hoàn tất không tiếp tục hiển thị như đang chạy; yêu cầu hết ngân sách được đánh dấu cần tiếp tục thay vì đã trả lời. Kết quả từng công việc và đáp án chung là hai cấp quan sát khác nhau. Việc một tác tử trả được nội dung không đủ để xem toàn bộ lượt nhóm đã thành công.

## 4.15. Trợ lý Sổ tay theo trang và theo đoạn

### 4.15.1. Đơn vị ngữ cảnh của Sổ tay

Trợ lý Sổ tay hỗ trợ đọc, giải thích và tổng hợp trong lúc người dùng biên soạn ghi chú. Đơn vị tương tác là trang và luồng trao đổi thuộc trang. Máy chủ kiểm người sở hữu, không gian làm việc, định danh trang, phiên bản và mã nội dung. Lịch sử trợ lý không được nhập chung với hội thoại Chat hoặc với một trang khác chỉ vì cùng chủ đề.

Một trang có thể có nhiều luồng trao đổi. Luồng mặc định và các luồng bổ sung giúp tách các mục tiêu như giải thích khái niệm, đối chiếu nguồn hoặc biên soạn. Khi đổi trang hay luồng, giao diện tải đúng lịch sử đã lưu. Đọc lịch sử không phải yêu cầu sinh mới và không được tạo thêm chi phí mô hình chỉ để mở lại một câu trả lời.

### 4.15.2. Nguồn, vùng chọn và neo nội dung

Người dùng có thể hỏi về nội dung trang, đoạn đang chọn hoặc các học liệu đã gắn. Đoạn bôi đen được gửi cùng thông tin neo để xác định chính xác phần đang bàn luận. Neo gồm ngữ cảnh đủ để kiểm trang và vị trí, thay vì chỉ giữ một chuỗi trích rời không biết xuất phát từ đâu. Khi nội dung đổi, hệ thống xác minh lại neo trước thao tác phụ thuộc vị trí.

Nội dung trang giúp hiểu câu hỏi nhưng không mặc nhiên trở thành nguồn học thuật độc lập. Với câu hỏi cần học liệu, trợ lý dùng dịch vụ truy hồi và kiểm bằng chứng chung. Các trích dẫn được lưu theo lượt trao đổi và giữ khả năng mở nguồn. Chế độ chỉ hỏi trang không được tự ý mở rộng sang toàn bộ kho hoặc ký ức riêng của người dùng.

### 4.15.3. Sinh, lưu và thao tác với câu trả lời

Trợ lý tạo câu trả lời trong phạm vi trang, nguồn và mô hình được chọn. Cặp câu hỏi–đáp án được lưu với phiên bản luồng và thông tin bằng chứng. Khóa chống trùng bảo vệ thao tác gửi lại; cập nhật phiên bản có điều kiện ngăn hai thao tác ghi ghi đè nhau. Một yêu cầu thất bại không được lưu như cặp trao đổi đã hoàn tất.

Người dùng có thể sao chép, xuất hoặc chèn câu trả lời vào trang. Chèn là thao tác do người dùng chủ động, không phải quyền chỉnh sửa nền của trợ lý. Nếu trang đã thay đổi từ khi tạo đáp án, giao diện yêu cầu xác nhận theo nội dung hiện tại. Sản phẩm không cung cấp bảng đề xuất sửa nhiều bước như một điều kiện sử dụng bắt buộc.

Khả năng tạo tệp phục vụ xuất nội dung là thao tác theo yêu cầu. Kho tệp không thay thế cấu trúc trang hoặc nguồn học liệu. Quyền xem và tải tệp được kiểm theo người tạo, trang và nguồn liên quan; không cho phép truy cập chéo lịch sử của người khác.

![Phạm vi trang, bằng chứng và lịch sử của Trợ lý Sổ tay](assets/diagram_05_notebook.png)

## 4.16. Hủy, chờ duyệt và phục hồi có giới hạn

### 4.16.1. Dừng và chỉnh sửa câu hỏi

Dừng là yêu cầu hủy một lượt cụ thể. Máy chủ kiểm chủ thể, đặt dấu hủy và ngăn công bố kết quả đến muộn. Giao diện kết thúc trạng thái chờ theo xác nhận hoặc trạng thái đã lưu, không chỉ dựa vào việc đóng kết nối mạng. Khi lượt vừa hoàn tất trước yêu cầu dừng, hệ thống giữ kết quả đã commit thay vì xóa nó theo phản hồi chậm của trình duyệt.

Chỉnh sửa câu hỏi là thay thế một nhánh hội thoại có kiểm soát. Hệ thống xác định điểm cắt lịch sử, chuẩn bị nhánh mới và chỉ công bố thay thế khi điều kiện giao dịch thỏa mãn. Kết quả của nhánh cũ không được trộn vào nhánh mới. Tệp, trích dẫn và thao tác phát sinh phải giữ liên kết đúng với thông điệp sinh ra chúng.

### 4.16.2. Duyệt hành động trước tác dụng phụ

Quyền công cụ và sự đồng ý thực hiện một hành động là hai điều kiện riêng. Một tác tử có quyền tạo sản phẩm học tập vẫn có thể phải dừng chờ người dùng duyệt hành động cụ thể. Yêu cầu duyệt khóa nội dung, tham số, mô hình, nguồn và phiên bản áp dụng; quyết định sau đó phải khớp với nội dung đã trình bày.

Chấp thuận một yêu cầu không mở mọi công cụ hoặc mọi hành động tương lai. Từ chối được áp dụng cho lượt gốc để tránh đổi tham số hoặc nhờ thành viên khác thực hiện lại cùng tác dụng phụ. Quyết định được xác thực bằng định danh, phiên bản và dấu chống lặp, không suy ra từ một câu trả lời văn bản có chữ đồng ý.

### 4.16.3. Điểm chờ, thời hạn và phục hồi

Tác tử có thể lưu điểm chờ khi cần làm rõ và lượt đã ở trạng thái đủ điều kiện. Câu trả lời tiếp theo của người dùng được kiểm phạm vi, phiên bản và thời hạn trước khi nối lại tác tử với phần ngân sách còn lại. Không được xem mỗi lần tiếp tục là một lần cấp lại toàn bộ hạn mức.

Phục hồi sau gián đoạn là hữu hạn và có điều kiện. Kết quả đã commit được giữ; thao tác ghi không rõ đã thực hiện hay chưa không được tự phát lại. Với công việc đọc đủ điều kiện, máy chủ có thể tạo lần thực hiện mới theo quyền giữ xử lý và xác nhận cần thiết. Khi nguồn, quyền hoặc cấu hình thay đổi, điểm chờ cũ không còn được dùng như thể đầu vào vẫn giống trước.

Cơ chế lưu bền giúp tránh thất lạc trạng thái, nhưng không đồng nghĩa tác tử được tự động chạy nền vô thời hạn. Tác vụ Study có hàng đợi riêng sau khi giao dịch được chấp nhận; đó là vòng đời khác với nhóm tác tử đang trả lời một yêu cầu tương tác.

## 5.1. Công nghệ và tổ chức hệ thống

Backend sử dụng Python, FastAPI, SQLAlchemy bất đồng bộ và schema Pydantic. Frontend sử dụng React, TypeScript và Vite, với các thành phần quản lý trạng thái máy chủ và trạng thái tương tác theo phạm vi. Hạ tầng gồm PostgreSQL, pgvector, Redis, MinIO, Neo4j và các nhóm worker Celery. Các công nghệ được lựa chọn theo trách nhiệm lưu trữ, xử lý nền và truy hồi, không được xem là các tác tử nghiên cứu.

:::table Trách nhiệm của các lớp hiện thực
| Lớp | Công nghệ hoặc thành phần | Trách nhiệm |
|---|---|---|
| Giao diện | React, TypeScript, Vite | Tương tác, nguồn, hội thoại, trạng thái và trình xem kết quả |
| API | FastAPI, Pydantic | Xác thực, kiểm hình dạng yêu cầu, quyền và giao thức trả lời |
| Dịch vụ nghiệp vụ | Hội thoại, tác tử, học liệu, hồ sơ, Sổ tay | Điều phối điều kiện nghiệp vụ và giao dịch |
| Công cụ và mô hình | Registry, bộ chuyển đổi provider, OCR/ASR, embedding, rerank | Xử lý chuyên biệt trong phạm vi được phép |
| Lưu trữ quan hệ và vector | PostgreSQL, pgvector | Chủ thể, phiên bản, bằng chứng, trạng thái và vector |
| Chỉ mục bổ trợ | Neo4j, Redis | Quan hệ học liệu, cache và điều phối theo phạm vi |
| Đối tượng và tác vụ nền | MinIO, Celery, FFmpeg | Tệp, hàng đợi và xử lý sản phẩm dài |

Mô-đun nghiệp vụ phân biệt tiếp nhận yêu cầu, thực thi, công bố và xử lý sau giao dịch. Phần sinh nội dung không được tự thay ràng buộc dữ liệu. Tác tử đi qua lớp công cụ có hợp đồng; hệ thống không thực thi mã tùy ý do mô hình viết để tạo tệp hoặc truy cập máy chủ.

![Xác thực, quản lý phiên và quyền tài nguyên](../../uml/report/figures/report_18_identity.png)

## 5.3. Hiện thực kho học liệu và nguồn đa phương thức

Kho học liệu cung cấp nhập tệp, danh mục, trạng thái xử lý và xem nguồn. Các trạng thái tiếp nhận, lập chỉ mục và làm giàu được phân biệt để người dùng biết tài liệu đã sẵn sàng ở kênh nào. Tải lên thành công không đồng nghĩa ảnh, bảng và chỉ mục ngữ nghĩa đều đã có thể truy hồi.

Đường tải trực tiếp hoặc qua URL ký trước kiểm thông tin tệp trước khi đưa vào hàng đợi. Tiền xử lý chuẩn hóa nội dung, giữ phiên bản cùng vị trí và công bố chỉ mục theo trạng thái. Bảng tính được trình bày theo hàng/cột; ảnh và trang có định vị để người dùng kiểm lại nhận định thay vì chỉ xem một chuỗi văn bản đã mất cấu trúc.

![Trình tự tiếp nhận và các nhánh lập chỉ mục học liệu](../../uml/report/figures/report_24_sequence_upload.png)

![Trạng thái tài liệu trong tiếp nhận và lập chỉ mục](../../uml/report/figures/report_25_document_states.png)

![Kho học liệu đa định dạng của bài toán thư viện mini](assets/01_sources.png)

Workspace minh họa có đặc tả, dữ liệu bảng, chính sách và hai ảnh dùng cho đọc thị giác. Tên, loại, trạng thái và nguồn của tài liệu được hiển thị để hỗ trợ lựa chọn đúng phạm vi. Việc quản lý tệp tạo ra trong hội thoại được phân biệt với kho học liệu đầu vào.

## 5.4. Hiện thực Chat, Agent và nhóm Agent

Giao diện Chat thống nhất vùng trao đổi, lựa chọn nguồn, mô hình và các bảng thông tin phụ. Người dùng đọc câu trả lời và mở trích dẫn để xem tài liệu gốc hoặc đoạn liên quan. Danh sách nguồn được liên kết với bằng chứng thực dùng trong đáp án; các con số mức liên quan phục vụ quan sát truy hồi, không được diễn giải thành xác suất mọi nhận định đều đúng.

![Chat với câu trả lời và trích dẫn đã lưu](assets/02_chat.png)

Agent riêng dùng cùng trải nghiệm trao đổi nhưng có cấu hình, kỹ năng và bộ nhớ riêng. Danh mục Agent cho phép mở hội thoại hoặc cấu hình; cấu hình được mở trong cùng ngữ cảnh để giảm việc chuyển sang trang không liên quan. Tệp đã tạo nằm trong phạm vi Agent, bên cạnh các học liệu gắn với tác tử; nguồn của tệp được giữ để người dùng phân biệt với tài liệu đã tải lên.

![Hội thoại với Agent có vai trò phân tích dữ liệu](assets/03_agent.png)

Nhóm Agent cung cấp hồ sơ nhóm và tab Nhiệm vụ. Câu trao đổi hiển thị tên thành viên và người được nhắc, còn chi tiết phân công được xem tại bảng nhiệm vụ. Cách tổ chức này tách hội thoại tự nhiên khỏi thông tin điều phối mà vẫn cho phép truy theo một yêu cầu đến từng kết quả thành viên.

![Hội thoại nhóm và thông tin phân công nhiệm vụ](assets/04_team.png)

Các hình giao diện sử dụng workspace minh họa thiết kế thư viện mini với đặc tả, dữ liệu bảng và sơ đồ. Đây là dữ liệu tổng hợp phục vụ đánh giá và trình diễn, không phải dữ liệu vận hành của một thư viện đã triển khai. Ảnh chụp thể hiện chức năng và kết quả tại thời điểm ghi nhận, không thay bảng đánh giá chất lượng trong Chương 6.

## 5.5. Hiện thực Study và vòng lặp luyện tập

Xưởng học tập khai báo 16 loại sản phẩm, sử dụng vòng đời tác vụ lưu bền với hợp đồng đầu ra riêng. Quiz và flashcard có cấu trúc tương tác, còn các sản phẩm phân tích hoặc tóm tắt giữ nội dung, nguồn và thông tin phục vụ xem hoặc xuất. Chức năng so sánh nguồn đòi hỏi ít nhất hai tài liệu phân biệt có quyền đọc; không biến một tài liệu thành hai nguồn chỉ để thỏa điều kiện.

:::table Các nhóm sản phẩm và yêu cầu kiểm tra
| Nhóm | Đầu ra | Điều kiện chính |
|---|---|---|
| Quiz và flashcard | Câu hỏi, đáp án hoặc mặt thẻ, giải thích và nguồn | Đủ cấu trúc; phân biệt chấm máy chủ với tự đánh giá |
| Tóm tắt và hệ thống hóa | Nội dung rút gọn, dàn ý, khái niệm hoặc bản đồ | Giữ ý nghĩa và phạm vi nguồn |
| Phân tích và đối chiếu | Bảng so sánh, trường hợp, lộ trình hoặc nội dung có cấu trúc | Điều kiện nguồn và kiểu sản phẩm tương ứng |
| Audio và video | Kịch bản, âm thanh hoặc tệp hình–tiếng | Tệp thực, nội dung, thời lượng và đồng bộ phù hợp |

![Quy trình tạo sản phẩm học tập và công bố kết quả](../../uml/report/figures/report_05_study.png)

![Vòng đời tác vụ sinh học liệu](../../uml/report/figures/report_27_study_states.png)

### 5.5.1. Chấm điểm và quan sát học tập

Client gửi các đáp án theo thứ tự; máy chủ đọc bộ câu hỏi cùng đáp án đã lưu để chấm. Khóa chống lặp bảo vệ việc nộp lại do mạng: cùng một bài làm không tạo hai quan sát, còn lượt làm mới có định danh mới. Yêu cầu thiếu đáp án hoặc chỉ số không hợp lệ bị từ chối theo hợp đồng thay vì lấy điểm do client tự khai báo.

Kết quả được liên kết với người học, chủ đề, tài liệu và bài làm. Flashcard giữ tín hiệu tự đánh giá, không được xem có cùng độ tin cậy với bài chấm máy chủ. Tương tác được trợ lý hỗ trợ không tự trở thành quan sát độc lập. Sự phân loại này được duy trì khi tổng hợp hồ sơ và lựa chọn bước học tiếp.

![Luyện tập, chấm điểm và ghi nhận quan sát](../../uml/report/figures/report_13_practice.png)

![Không gian học tập và các nội dung tự luyện](assets/06_learning.png)

### 5.5.2. Sinh media và xuất tệp

Sinh video kết hợp kịch bản, kế hoạch cảnh, ảnh, chữ hoặc công thức, tổng hợp giọng nói và ghép tệp. Kế hoạch cảnh được kiểm về số lượng, nội dung và độ bao phủ trước khi tạo tài nguyên. Ảnh hợp lệ và cảnh hợp lệ được giữ; việc xử lý lại được giới hạn theo chính sách của tác vụ. Bản xem trước và bản xuất sử dụng cùng tài nguyên đã ghép để giảm khác biệt hình thức.

![Tách kiểm ảnh, lời dẫn và tệp media đầu ra](../../uml/report/figures/report_14_media.png)

Kịch bản hợp lệ không có nghĩa đã tạo đủ ảnh hoặc đã có MP4 đọc được. Hệ thống phân biệt trạng thái các giai đoạn và chỉ gắn tệp khi có sản phẩm thực. Độ đúng, khả năng giải mã và chất lượng giảng giải là các tiêu chí khác nhau; kết quả trong Chương 6 được giới hạn theo sản phẩm đã đo.

## 5.6. Bộ nhớ, cá nhân hóa và Trợ lý Sổ tay

Bộ nhớ được tách theo người dùng, Agent và nhóm. Nội dung ứng viên cần xác nhận được hiển thị riêng với nội dung được phép khai thác. Lịch sử phiên bản và thao tác khôi phục hỗ trợ người dùng kiểm soát thay đổi; hệ thống không tự suy ra rằng một dữ kiện ghi nhớ là kết quả đo năng lực học tập.

Quyết định học tập có cấu trúc gồm hành động, chủ đề, thời lượng, lý do và các phương án liên quan. Khi có hành động cần đồng ý, người dùng xem nội dung trước khi chấp thuận hoặc từ chối. Dữ liệu lịch sử được nạp lại từ máy chủ để tránh thể hiện hành động đang chờ như đã thực hiện thành công.

![Đề xuất chẩn đoán khi hồ sơ chưa có đủ quan sát](assets/07_decision.png)

Sổ tay cung cấp trình biên tập trang cùng trợ lý bên cạnh. Người dùng chọn đoạn cần hỏi, chọn nguồn phù hợp và trao đổi trong luồng của trang. Các thao tác dưới câu trả lời gồm chèn, sao chép và xuất. Khi trang đổi, thao tác chèn cần xác nhận thay vì âm thầm thay nội dung mới bằng một kết quả được tạo từ bản cũ.

![Trang Sổ tay và lịch sử trao đổi theo trang](assets/05_notebook.png)

Hành trình học trình bày lộ trình và tiến độ đã được lưu khi có dữ liệu, không tự tạo lộ trình hoặc kết quả học giả để lấp trạng thái rỗng. Sản phẩm không mở một bảng nghiên cứu nội bộ riêng như bước bắt buộc; việc đọc và tổng hợp học liệu được thực hiện trong Chat, Agent, nhóm hoặc Trợ lý Sổ tay.

## 5.7. Cấu hình mô hình và quan sát hoạt động

Cấu hình AI quản lý nguồn mô hình, tài khoản kết nối và khóa theo quyền của người dùng. Danh mục mô hình, khả năng được tài khoản cung cấp và trạng thái đã xác minh lời gọi là các thông tin khác nhau. Có tên mô hình trong danh mục không bảo đảm tài khoản còn hạn mức hoặc một yêu cầu thị giác cụ thể sẽ thành công.

Bộ lựa chọn giữ ranh giới giữa chọn thủ công và tự động. Thực nghiệm dùng mô hình cố định để tránh lẫn tác động của kiến trúc với tác động của mô hình. Những chuyển đổi dự phòng được phép ở một số sản phẩm nền cần lưu thông tin mô hình thực tế; chúng không tạo quyền tự thay mô hình trong phép đối sánh đã khóa.

![Quản lý danh mục mô hình và trạng thái kết nối](../../uml/report/figures/report_15_catalog.png)

Hoạt động hệ thống được quan sát qua lượt thực thi, bước, thời gian, token, lỗi và trạng thái tác vụ. Thống kê giúp phát hiện độ trễ hoặc lỗi provider, không đo trực tiếp tính đúng của câu trả lời. Nội dung riêng tư được tách khỏi dữ liệu vận hành công bố; chức năng quản trị tiếp tục kiểm vai trò của người sử dụng.

![Theo dõi hoạt động, thống kê và thông báo](../../uml/report/figures/report_19_operations.png)

### 5.7.1. Điều hướng và trạng thái tương tác

Các vùng nghiệp vụ gồm học liệu, Chat, danh mục Agent, học tập, Sổ tay, bộ nhớ và cấu hình. Ngăn phụ mở theo nhu cầu để giữ diện tích đọc trên màn hình hẹp. Trạng thái tải, rỗng, lỗi, chờ duyệt và kết quả đã lưu được phân biệt theo đối tượng đang mở. Phản hồi đến muộn của một lựa chọn cũ không được thay dữ liệu của workspace hoặc hội thoại hiện tại.

## 5.8. Kịch bản sử dụng tích hợp

Một kịch bản trung tâm bắt đầu bằng chọn học liệu, hỏi quy tắc hoặc đối chiếu sơ đồ, sau đó yêu cầu Agent phân tích sâu và nhóm thực hiện các phần việc có phụ thuộc. Người dùng mở nguồn để kiểm dữ kiện, xem tab Nhiệm vụ để theo phân công và ghi lại kết luận trong Sổ tay. Khi cần luyện tập, người dùng tạo sản phẩm học tập và nhận đề xuất phù hợp dữ liệu hồ sơ hiện có.

:::table Liên hệ chức năng với mục tiêu sử dụng
| Bước | Tác nhân hoặc thành phần | Kết quả cần quan sát |
|---|---|---|
| Đọc học liệu | Chat và truy hồi đa phương thức | Dữ kiện, nguồn và phần chưa xác định |
| Phân tích chuyên biệt | Agent có vai trò và kỹ năng | Kết quả đúng phạm vi, không tự cấp công cụ |
| Chia việc nhiều bước | Trưởng nhóm, thành viên và bộ lập lịch | Công việc, phụ thuộc, kết quả và bản tổng hợp |
| Biên soạn ghi chú | Trợ lý Sổ tay | Ngữ cảnh theo trang và thao tác chèn do người dùng chọn |
| Luyện tập và tư vấn | Study, hồ sơ và quyết định học tập | Bài làm có nguồn và đề xuất không vượt dữ liệu năng lực |

Kịch bản mô tả mục tiêu nghiệp vụ và cách quan sát, không xác nhận mọi lượt thực hiện đều đạt. Kết quả mô hình thật được đánh giá riêng trong Mục 6.11. Các quan sát chưa có hoặc bài làm chưa được thực hiện không được thêm vào hồ sơ chỉ để minh họa tiến độ học.

## 6.7. Kiểm thử chức năng và tính nhất quán

Kiểm thử kỹ thuật được tổ chức theo các ranh giới có rủi ro: xác thực và quyền truy cập, phiên bản nguồn, vòng đời hội thoại, vòng lặp công cụ, phụ thuộc công việc nhóm, giao dịch công bố và hồ sơ học tập. Các phép kiểm này đánh giá điều kiện đúng của phần mềm. Ở những ca cần kiểm soát thứ tự hoặc lỗi nhà cung cấp, phản hồi mô hình được giả lập để tái hiện tình huống xác định.

:::technical_results

Các kết quả của những bộ kiểm thử có giao nhau được trình bày riêng, không cộng thành tổng số mẫu độc lập. Kết quả trên môi trường cô lập không thay đánh giá nội dung trả lời bằng mô hình thật. Kiểm thử giao diện đánh giá thao tác, bố cục và trạng thái; nó không tự xác nhận tính đúng của mọi câu trả lời xuất hiện trên màn hình.

### 6.7.1. Các bất biến được kiểm tra

:::table Bất biến kỹ thuật theo bốn bề mặt tương tác
| Phạm vi | Điều kiện cần giữ | Ý nghĩa |
|---|---|---|
| Chat | Cùng chủ thể, hội thoại và nhánh; chống trùng; dừng và chỉnh sửa không ghi kết quả muộn | Bảo vệ tính nhất quán của trao đổi |
| Agent riêng | Chỉ gọi công cụ được cấp; kiểm phiên bản; bằng chứng còn quyền; không tự nâng ngân sách | Ràng buộc mức tự chủ |
| Nhóm Agent | Một lần thực hiện đang giữ mỗi công việc; phụ thuộc chờ kết quả đã lưu; kết quả gắn đúng người và việc | Bảo vệ điều phối và dữ liệu dùng chung |
| Trợ lý Sổ tay | Lịch sử theo trang/luồng; ghi có điều kiện; chèn kiểm nội dung trang | Không trộn hoặc ghi đè ngữ cảnh |
| Quyết định học tập | Chấm từ đáp án máy chủ; chống ghi quan sát lặp; không dùng hỗ trợ làm bài như bằng chứng độc lập | Bảo vệ xuất xứ của hồ sơ |
| Tệp và nguồn | Kiểm quyền, phiên bản và nguồn sinh khi tải | Không làm rò dữ liệu qua tài nguyên phụ |

### 6.7.2. Giới hạn của kiểm thử kỹ thuật

Tính đúng của cơ chế kiểm quyền không làm mô hình hết nhầm lẫn. Công việc được lưu với trạng thái hoàn tất chỉ xác nhận đã có kết quả theo hợp đồng, không chứng minh kết quả đó đầy đủ hoặc tối ưu. Chất lượng phối hợp cần xét thêm mục tiêu người dùng, nội dung từng kết quả và bản tổng hợp cuối. Thử tải dài hạn và khả năng sẵn sàng quy mô lớn chưa được xác lập từ các bộ hồi quy này.

## 6.8. Kết quả sản phẩm học tập và media

Sản phẩm Study được kiểm ở hai cấp: hợp đồng đầu ra và tệp hoặc nội dung thực tế. Quiz cần đáp án cùng cơ chế chấm; bảng so sánh cần nhiều nguồn đọc được; audio và video cần tệp tải được, giải mã được và nội dung phù hợp nguồn. Trạng thái tác vụ hoàn tất không thay thế đánh giá sư phạm hoặc kiểm tra tệp xuất.

Các phép đo media lịch sử ghi nhận MP3 dài 370,872 giây và MP4 dài 241,084 giây với 15 ảnh. Chúng xác nhận những tệp cụ thể đã được tạo và đọc ở thời điểm đo, không chứng nhận mọi cấu hình sinh hiện hành. Các lần sinh video khác có lỗi và chưa có bằng chứng đủ để kết luận độ ổn định trên mọi đầu vào. Vì vậy, báo cáo không dùng số loại sản phẩm hỗ trợ để suy ra tỷ lệ sinh thành công hoặc chất lượng giảng dạy.

Đối với cá nhân hóa, hoàn thành một bài tự luyện không tự trở thành quan sát năng lực nếu đáp án đã được trợ lý cung cấp. Hồ sơ chỉ được cập nhật theo loại tín hiệu và nguồn phù hợp. Ranh giới này giúp tránh tạo tiến bộ giả từ việc sử dụng tính năng sinh nội dung.

## 6.10. Tổng hợp kết quả theo câu hỏi nghiên cứu

:::table Mức bằng chứng của các câu hỏi nghiên cứu
| Câu hỏi | Kết quả đã quan sát | Kết luận trong phạm vi dữ liệu |
|---|---|---|
| RQ1: Truy hồi đa phương thức | Fusion ảnh/bảng tăng ở nhóm chỉ ảnh nhưng Recall@5 chung thấp hơn kết hợp văn bản; khoảng tin cậy chênh lệch chứa 0 | Chưa chứng minh cải thiện chung hoặc hỏi đáp toàn kho |
| RQ2: Kiểm chứng | RAGTruth có recall 83,33% nhưng precision 35,71% trên 30 response | Có khả năng phát hiện lỗi, còn báo nhầm; chưa chứng minh ưu thế so baseline paper |
| RQ3: Phối hợp nhiều bước | Có công việc độc lập và trao đổi thật; các lượt nhóm vẫn có hết ngân sách và lỗi tổng hợp hoặc provider | Cơ chế nhóm đã hiện thực, độ ổn định và lợi ích so một tác tử chưa được chứng minh đầy đủ |
| RQ4: Quyết định cá nhân | Beta giảm Brier so cách tính cũ, chưa tốt bằng logistic; bộ ràng buộc tổng hợp có kết quả phù hợp đặc tả | Có bằng chứng ước lượng và tuân thủ điều kiện; chưa chứng minh hành động tối ưu hoặc learning gain |

Các cấu hình nội bộ trên ba câu hỏi chỉ cung cấp phép thử chức năng nhỏ. Chưa có đối sánh hoàn chỉnh với Self-RAG, CRAG và MAIN-RAG trong cùng giao thức. Do đó, báo cáo không kết luận hệ thống vượt các phương pháp này. Những kết quả âm và các lượt không hoàn tất là một phần của đánh giá, không bị thay bằng các ví dụ trình diễn thuận lợi.

## 6.11. Đánh giá tích hợp trên workspace thư viện mini

### 6.11.1. Dữ liệu và thiết kế tình huống

Workspace đánh giá gồm tám học liệu tổng hợp ở các định dạng Markdown, Word, CSV, Excel, PDF, văn bản và hai ảnh sơ đồ/giao diện. Nội dung mô tả một bài toán thiết kế thư viện mini, có chính sách hiện hành, bản nháp cũ, quy tắc mượn chưa đầy đủ, ma trận quyền và mô hình dữ liệu. Bốn Agent mang vai trò trưởng nhóm, phân tích yêu cầu, thiết kế dữ liệu và kiểm tra. Kỹ năng hướng dẫn phương pháp đọc, đối chiếu và báo giới hạn, không chứa đáp án kỳ vọng của ca kiểm.

Bộ tình huống kiểm dữ kiện có nguồn, phần chưa được quyết định, yêu cầu thông tin riêng, xung đột phiên bản, giới hạn nguồn được chọn, đọc bảng quyền, đối chiếu ảnh với bảng, nhận diện chi tiết chỉ có trong ảnh, phân công kiểm tra biên và tư vấn học khi thiếu hồ sơ. Đáp án kỳ vọng không được đưa vào kho học liệu. Bộ này do AI hỗ trợ xây dựng và rà soát, thuộc đánh giá phát triển; chưa phải tập kiểm độc lập có nhãn chuyên gia.

### 6.11.2. Điều kiện chạy và cách đọc kết quả

Mô hình sinh được giữ là gemini-3.1-flash-lite; tổng hạn mức đầu vào của một lượt là 32.000 token. Đợt đầu cho phép bốn lần gọi công cụ. Các đợt nhóm tiếp theo cho phép tám lần gọi, giữ hạn mức token. Vì điều kiện thay đổi và có tái kiểm câu hỏi cũ, các đợt không được gộp thành một tỷ lệ độ chính xác. Một số ca nhóm yêu cầu tối đa 16 bước trong miền tham số cho phép; giá trị này khác mặc định tám bước của sản phẩm.

Kết quả được phân thành đạt, đạt một phần, không đạt nội dung và lỗi thực thi. Đạt nội dung đòi hỏi đáp ứng yêu cầu cùng căn cứ phù hợp; đạt một phần thể hiện thiếu một điều kiện dù có dữ kiện đúng. Lỗi provider hoặc quota được giữ trong số yêu cầu đã thử và báo riêng với lỗi nội dung. Bộ dò từ khóa chỉ hỗ trợ sàng lọc, không được dùng thay đánh giá đáp án.

:::live_results

### 6.11.3. Phân tích theo bề mặt tương tác

Chat và Agent riêng có trường hợp trả đúng chính sách mượn, phân biệt phiên bản và đọc bảng quyền. Một số câu ảnh đọc đúng chi tiết nhưng thiếu trích dẫn đã lưu hoặc chưa đối chiếu đầy đủ nguồn thứ hai. Trợ lý Sổ tay có câu trả lời đúng nguồn, đồng thời còn trường hợp thêm hướng dẫn dư hoặc lỗi nhà cung cấp. Vì vậy, đúng một dữ kiện không đồng nghĩa đáp ứng toàn bộ yêu cầu.

Ở nhóm Agent, có lượt thành viên trả đúng kết quả và trưởng nhóm tổng hợp thành công. Tuy nhiên, các nhiệm vụ phức tạp hơn vẫn có trường hợp hết ngân sách hoặc không có đáp án cuối. Có ba lần thực hiện chồng lấp về thời gian chứng minh khả năng chạy song song, nhưng chưa chứng minh ba nhiệm vụ cùng hoàn thành đúng. Các kết quả công việc đã lưu được phân biệt với trạng thái thành công của lượt gốc.

Ca tư vấn học trong workspace cũng cho thấy giới hạn về tính phù hợp: có câu trả lời tránh bịa năng lực nhưng đưa bài tập quá chung hoặc chỉ tóm tắt tài liệu thay vì đáp ứng thời lượng luyện tập. Điều này khác lỗi tạo quan sát giả và cần được đo bằng độ phù hợp với nhiệm vụ. Kết quả tổng hợp chưa đủ để chứng nhận nhóm ổn định hoặc mọi bề mặt tương đương chất lượng.

### 6.11.4. Nguy cơ đối với tính hợp lệ

Các câu hỏi cùng workspace chia sẻ nhiều học liệu và quy tắc nên không phải toàn bộ quan sát độc lập. Tái kiểm sau điều chỉnh được xem là dữ liệu phát triển, không phải một tập kiểm mới. Quota và tải nhà cung cấp có thể làm thay đổi tỷ lệ hoàn tất. Mẫu nhỏ, nhãn do AI hỗ trợ và điều kiện ngân sách khác nhau giới hạn khả năng suy rộng; báo cáo không dùng các lượt này để khẳng định khác biệt có ý nghĩa thống kê hoặc hiệu quả sư phạm.

# CHƯƠNG 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1. Kết quả của đề tài

TheDocAI hiện thực một hệ thống web kết nối quản lý học liệu, hỏi đáp có nguồn, tác tử độc lập, nhóm tác tử và hỗ trợ quyết định học tập. Học liệu được chuẩn hóa thành đơn vị bằng chứng giữ nguồn và vị trí; các dịch vụ truy hồi và kiểm chứng được dùng chung nhưng quyền, lịch sử và bộ nhớ vẫn được cô lập theo phạm vi. Người dùng có thể sử dụng Chat, Agent riêng, nhóm hoặc Trợ lý Sổ tay tùy mục tiêu.

:::table Kết quả theo ba trọng tâm và giới hạn đánh giá
| Trọng tâm | Kết quả hiện thực | Bằng chứng đánh giá | Giới hạn còn lại |
|---|---|---|---|
| AI đa tác tử tự chủ | Vòng lặp hành động, công cụ có quyền, nhóm có bảng nhiệm vụ và thành viên độc lập | Kiểm bất biến thực thi và các tình huống tích hợp có kết quả lưu | Chưa chứng minh lợi ích chất lượng hoặc ổn định của nhóm trên tập lớn cùng ngân sách |
| Phân tích học liệu đa phương thức | Biểu diễn có nguồn, ảnh/bảng native, chỉ mục và định vị bằng chứng | MultiModalQA candidate retrieval và các ca đọc bảng/ảnh | Chưa có QA đầu cuối toàn corpus; fusion cố định chưa cải thiện chung |
| Quyết định học tập cá nhân | Quan sát có nguồn, ước lượng trạng thái, chẩn đoán và ràng buộc hành động | Cognitive Tutor replay và tình huống tuân thủ điều kiện | Chưa có nhãn hành động tối ưu và thử nghiệm learning gain |
| Sản phẩm tích hợp | Bốn bề mặt tương tác, lưu lịch sử, kiểm quyền và thao tác tệp | Hồi quy, kiểm trình duyệt và các lượt mô hình thật được phân loại | Chưa bảo đảm mọi đầu ra hoặc mọi dịch vụ ngoài đều thành công |

## 7.2. Đóng góp kỹ thuật và ý nghĩa nghiên cứu

Đóng góp kỹ thuật nằm ở cách liên kết bằng chứng đa phương thức, điều phối có trạng thái và quyết định học tập có ràng buộc. Hệ thống làm rõ dữ liệu nào là ngữ cảnh, dữ liệu nào là bằng chứng và điều kiện nào cho phép công bố hoặc thực hiện hành động. Các ranh giới này có ý nghĩa thực tiễn đối với ứng dụng học tập, nơi một câu trả lời thuyết phục chưa đủ để thay thế nguồn và quan sát năng lực.

Kiến trúc nhóm tách trách nhiệm lập việc của trưởng nhóm khỏi vòng lặp thực hiện của thành viên. Công việc, phụ thuộc, quyền giữ xử lý và kết quả được lưu như trạng thái nghiệp vụ, giúp quan sát quá trình phối hợp và bảo vệ tính nhất quán. Trách nhiệm tổng hợp cuối vẫn thuộc trưởng nhóm; quyền tự chủ của thành viên không loại bỏ yêu cầu kiểm chứng hoặc điều phối tài nguyên chung.

Về nghiên cứu, thực nghiệm thành phần cung cấp cả kết quả thuận lợi và kết quả chưa cải thiện. Thêm phương thức ảnh/bảng có thể tăng khả năng giải quyết câu hỏi thị giác nhưng cũng làm giảm truy hồi chung khi hợp nhất chưa phù hợp. Kiểm chứng có thể phát hiện lỗi nhưng đồng thời báo nhầm. Ràng buộc hành động giúp tránh một số đề xuất không hợp lệ nhưng chưa chứng minh hiệu quả học tập. Các phát hiện này xác định điều kiện cần đánh giá thay vì khẳng định ưu thế từ số lượng tác tử.

## 7.3. Hạn chế

Hạn chế thứ nhất là phạm vi thực nghiệm. Đối sánh nội bộ hiện có mẫu nhỏ; phép đo truy hồi không thay phép đo đáp án đầu cuối; chưa tái lập đủ các baseline nghiên cứu trong cùng điều kiện. Việc chưa có đánh giá độc lập và nhãn chuyên gia làm giới hạn kết luận về mức hữu ích, chất lượng sư phạm và hành động tối ưu.

Hạn chế thứ hai là độ ổn định của tương tác nhiều tác tử. Chi phí ngữ cảnh và kiểm chứng cùng chia ngân sách với các tác vụ thành viên. Lỗi quota, provider hoặc thiếu phần tổng hợp có thể khiến yêu cầu không hoàn tất dù đã có một số kết quả đúng. Lưu bền và phục hồi có điều kiện bảo vệ trạng thái, nhưng không làm mất các giới hạn tài nguyên hoặc bảo đảm thành công.

Hạn chế thứ ba là mức hiểu đa phương thức và media. Hệ thống có kênh ảnh và bảng độc lập, nhưng audio chủ yếu đi qua phiên âm và chưa có xử lý video liên tục native. Chức năng sinh media có điều kiện kỹ thuật và chất lượng riêng; một tệp lịch sử hợp lệ không chứng nhận mọi lượt sinh mới. Sản phẩm chưa được đánh giá đủ để kết luận mức sẵn sàng vận hành công khai quy mô lớn.

## 7.4. Hướng nghiên cứu tiếp nối

Ưu tiên đánh giá là xây dựng tập kiểm mới theo nhóm nhiệm vụ và phương thức, khóa cấu hình trước chạy, so sánh theo từng câu hỏi và báo khoảng tin cậy phù hợp đơn vị độc lập. Baseline nội bộ và bản vận dụng phương pháp paper cần được ghi đúng tên; các điểm không thể đồng nhất về mô hình, nguồn hoặc ngân sách cần được công bố thay vì che trong một bảng tổng hợp.

Khảo sát loại bỏ thành phần nên kiểm riêng Critic, truy hồi sửa sai, kênh ảnh/bảng, cơ chế phối hợp và điều kiện quyết định học tập. Ngoài tính đúng và trích dẫn, cần đo token, độ trễ, tỷ lệ hoàn tất và từ chối nhầm. Giải pháp nhiều tác tử chỉ có ý nghĩa khi lợi ích nhiệm vụ tương xứng với chi phí và độ phức tạp tăng thêm.

Đối với cá nhân hóa, bước tiếp theo là đánh giá hành động bằng nhãn chuyên gia và nghiên cứu người học tự nguyện với đối chứng phù hợp. Chỉ sau thiết kế đó mới xem xét kết luận về cải thiện kết quả học tập. Đối với hệ thống, hướng tối ưu là giảm lặp ngữ cảnh, dự trù tài nguyên chính xác hơn và mở rộng đánh giá phục hồi mà vẫn giữ quyền cùng điều kiện công bố.

## 7.5. Kết luận

Đề tài đã xây dựng TheDocAI như một hệ thống hỗ trợ phân tích học liệu và tư vấn học tập với mức tự chủ có kiểm soát. Kiến trúc kết nối vòng lặp tác tử, cộng tác nhóm, bằng chứng đa phương thức và quan sát học tập có nguồn trong một sản phẩm thống nhất. Các chức năng được hiện thực đi kèm kiểm tra ranh giới quyền, trạng thái và lưu trữ; kết quả thực nghiệm được phân biệt với minh họa chức năng.

Các số liệu hiện có chưa đủ để khẳng định hệ thống vượt các phương pháp nghiên cứu liên quan, nhóm tác tử luôn tốt hơn một tác tử hoặc người học tiến bộ nhờ sử dụng sản phẩm. Kết quả của đề tài là nền tảng tích hợp cùng các phép đo có phạm vi rõ, cho phép nhận diện những điều kiện hiệu quả và các giới hạn cần tiếp tục kiểm chứng. Đây là cơ sở để phát triển một trợ lý học tập có trách nhiệm, trong đó chất lượng được đánh giá bằng căn cứ và kết quả nhiệm vụ thay vì chỉ bằng sự trôi chảy của câu trả lời.
