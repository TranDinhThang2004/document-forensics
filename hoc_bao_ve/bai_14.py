"""Vấn đáp. Nói trước khi xem ý chính, tự đánh giá sau mỗi câu."""
from random import sample

CAU_HOI = [
    ("01", "Em đã làm phần nào và phối hợp với bạn còn lại ở đâu?",
     "Nêu phần mình thực sự thực hiện. Phía pháp chứng cung cấp bằng chứng, vị trí, dữ liệu trước/sau. team.py chuyển sự kiện và ghép ngữ cảnh cho dịch vụ AI và giao diện của nhóm."),
    ("01", "Tại sao chỉ đổi một số mà đề tài này đáng làm?",
     "Thay 5 thành 10 làm thời hạn tăng gấp đôi. Số ký tự thay đổi ít, ảnh hưởng nghiệp vụ có thể lớn. Cần thấy cả hai câu, vị trí và nguồn bằng chứng."),
    ("02", "Tại sao không chuyển tất cả sang văn bản thuần?",
     "Mất kiểu chữ, cấu trúc bảng, ảnh và quan hệ. Nội dung đã xóa hay ghi chú có thể nằm ở phần khác. Đọc cấu trúc rồi đối chiếu hình ảnh."),
    ("02", "Một đoạn Word có thể có mấy run?",
     "Có thể không có run hoặc có nhiều run. Một run là một lượt nội dung có thuộc tính định dạng. Cùng một câu có thể bị chia khác nhau giữa hai lần lưu."),
    ("03", "Có một file, em biết được ai sửa và sửa lúc nào không?",
     "Chỉ đọc dấu vết còn lưu, gồm tên và thời gian do tài liệu khai báo. Cần đối chứng với nguồn độc lập. Chấp nhận thay đổi có thể làm mất vết cũ."),
    ("03", "Phân biệt hai ví dụ thời hạn trong đồ án.",
     "Một tệp inspection_demo có dấu xóa 15 ngày, chèn 30 ngày. Cặp original và text cho thấy hai bản khác nhau 5 và 10 ngày. Hai nguồn bằng chứng khác nhau."),
    ("04", "SHA-256 khác nhau có phải nội dung bị giả mạo?",
     "Chỉ biết hai chuỗi byte khác nhau. Lưu lại, nén lại hoặc sửa thuộc tính cũng làm đổi mã. Muốn biết khác ở đâu phải kiểm tra thành phần."),
    ("04", "Nếu style.docx đổi định dạng mà chữ y hệt thì sao?",
     "Mẫu này đổi styles và package, content giữ nguyên. Chỉ so mã thành phần khi hai bản dùng cùng cấu hình chuẩn hóa."),
    ("05", "Nếu chèn một đoạn đầu trang, tại sao không so đoạn i với đoạn i?",
     "Các đoạn sau có thể lệch chỉ số. _align dùng SequenceMatcher để neo phần trùng rồi ghép phần chưa khớp theo thứ tự. Đoạn lặp hoặc đảo chỗ có thể ghép sai."),
    ("05", "p-0007 và chg-000000 biểu thị gì?",
     "Một mã xác định đoạn trong biểu diễn tài liệu, một mã xác định sự kiện trong lần so sánh. Đoạn chỉ số 7 là đoạn thứ 8 trong danh sách, không phải trang 7."),
    ("06", "Vì sao báo cáo chi tiết có hai sự kiện mà giao diện chỉ có một?",
     "Đổi chữ làm thay cả phần XML. Khi đã có sự kiện cụ thể, project_changes lọc package.part.modified khỏi danh sách nhóm để tránh tính lặp. report.json còn chi tiết."),
    ("07", "Vì sao thấy thay đổi trong XML nhưng không có vùng tô?",
     "Nội dung có thể bị ẩn, trùng lặp hoặc không khớp tọa độ ảnh. link_regions yêu cầu chuỗi duy nhất và giao vùng pixel đổi. Chưa định vị khác với chưa phát hiện."),
    ("07", "Có thể căn cứ vào số pixel khác nhau để suy ra mức độ nghiêm trọng không?",
     "Không. Đổi phông có thể làm cả trang dịch chuyển, một chữ số có thể đổi nghĩa vụ nhưng chỉ tác động vài pixel."),
    ("08", "Bấm Phân tích tài liệu thì hàm nào tiếp nhận?",
     "React gửi original và modified tới POST /api/analyze. workspace_analyze gọi analyze rồi trả workspace.json. POST /analyze trả báo cáo chi tiết."),
    ("08", "Vì sao dùng FastAPI và ứng dụng có cần XAMPP không?",
     "Dịch vụ Python nhận tệp và gọi trực tiếp bộ phân tích. Uvicorn phục vụ API và bản React đã build. Thư mục htdocs chỉ là nơi đặt mã. Không cần Apache hoặc MySQL."),
    ("09", "HMAC khác chữ ký tài liệu thế nào?",
     "HMAC với khóa bí mật cục bộ xác thực danh mục kết quả. Chữ ký Office hoặc PDF liên quan phần tài liệu đã ký. Cả hai cần được diễn giải đúng phạm vi."),
    ("09", "Nếu người quản trị có cả khóa và quyền ghi thư mục thì sao?",
     "Có thể tạo lại niêm phong. Cần phân quyền, giữ biên nhận độc lập và quản lý khóa. Khớp niêm phong không chứng minh tài liệu ban đầu là đúng."),
    ("09", "SQLite có chứng minh lịch sử thực sự của tài liệu không?",
     "Không. parent_id liên kết phiên bản theo chiều người dùng chọn trong lần đối chiếu. Muốn chứng minh lịch sử cần nhật ký độc lập."),
    ("10", "Một ô công thức được thay bằng số cho cùng kết quả thì phát hiện ra sao?",
     "So kiểu ô và biểu thức đã lưu tại cùng tọa độ. Khi một trong hai phía là công thức, sự kiện có thể thuộc nhóm formula. Ứng dụng không tính lại để xác nhận số liệu."),
    ("10", "Ẩn và xóa slide khác nhau ở đâu?",
     "Slide ẩn còn mã định danh, nội dung và cờ hiển thị. Slide bị xóa mất bản ghi tương ứng. Nếu tạo lại slide với mã mới, có thể bị hiểu là xóa rồi thêm."),
    ("11", "PDF có tiêu đề là chữ thật và thân là ảnh thì sao?",
     "Bộ đọc chỉ thử OCR trên trang có ảnh hoặc nét vẽ mà không lấy được chữ. Tiêu đề có thể khiến phần ảnh bị bỏ qua. Cần xem bản gốc."),
    ("11", "Chữ ký PDF khớp có đảm bảo bản đang xem được ký toàn bộ không?",
     "Xem phạm vi ENTIRE_FILE hay ENTIRE_REVISION và các lần lưu sau. Chưa xác minh chuỗi tin cậy, thu hồi chứng thư hay danh tính người ký."),
    ("12", "Bỏ AI thì còn làm được gì?",
     "Bộ đọc, mã băm, đối chiếu cấu trúc, so ảnh và kiểm tra niêm phong độc lập về chức năng. Không có mô hình phù hợp thì không có dự đoán ngữ nghĩa. Điểm luật là nhánh riêng."),
    ("12", "Vì sao thay 5 thành 10 được HIGH nhưng điểm cặp chỉ 15,89?",
     "HIGH là nhãn tác động một câu. Điểm cặp theo luật gồm 9 điểm đổi số, khoảng 4,67 điểm văn bản và 2,22 điểm mật độ. Dưới 25 nên LOW."),
    ("12", "Mô hình ngữ nghĩa nhận gì và trả gì?",
     "Cặp văn bản đã ghép. MiniLM cung cấp biểu diễn để tính cosine. Hồi quy logistic dùng sáu đặc trưng, gồm hai cosine, khoảng cách từ, chênh lệch độ dài, thay số, thay phủ định. Đầu ra là nhãn tác động."),
    ("13", "F1 87,15% có phải độ chính xác AI không?",
     "Đó là F1 vi mô khi đối chiếu loại và số sự kiện trên 70 cặp DOCX. Thí nghiệm phân loại văn bản riêng trên 120 mẫu có macro-F1 0,669."),
    ("13", "Vì sao 58/70 khác 87,15%?",
     "58/70 đòi hỏi cả cặp khớp hoàn toàn về loại và số lượng. F1 tổng hợp các sự kiện, kể cả phần đúng trong những cặp chưa khớp hết."),
    ("13", "Điểm yếu nào em ưu tiên khắc phục?",
     "IoU dựng lại là 0,0018, trên ảnh tham chiếu là 0,3106. Cần chuẩn hóa bộ dựng, gán nhãn trên đúng ảnh xuất và kiểm tra trên mẫu độc lập."),
    ("13", "Có thể khẳng định độ chính xác cho cả bốn định dạng không?",
     "Chưa. Ba cặp mở rộng kiểm tra chức năng, chưa đủ đo độ chính xác. Cần mẫu thật, nhãn độc lập theo loại, và đo lỗi OCR riêng cho chữ số, dấu tiếng Việt."),
    ("13", "Đề tài đóng góp gì so với Word Compare?",
     "Kết hợp kiểm tra một tệp, đối chiếu cấu trúc và ảnh, nhiều định dạng, giải thích rủi ro và lưu hồ sơ có niêm phong. Sáu cặp Word đối chứng không đủ kết luận công cụ nào chính xác hơn."),
]


def thi():
    print("Nói câu trả lời trong 45 giây, nêu ví dụ và giới hạn.")
    can_on = []
    for stt, (bai, cau, y) in enumerate(sample(CAU_HOI, 6), 1):
        print(f"\nCâu {stt}/6. {cau}")
        input("Trả lời thành tiếng rồi nhấn Enter để xem ý chính. ")
        print(y)
        if input("Đã giải thích được bằng lời mình? Gõ 1 nếu được, Enter nếu cần ôn. ").strip() != "1":
            can_on.append((bai, cau))
    print("Tự đánh giá được", 6 - len(can_on), "/ 6 câu.")
    for bai, cau in sorted(can_on):
        print("Ôn bài", bai, "–", cau)


if __name__ == "__main__":
    thi()
