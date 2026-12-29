import test from "node:test";
import assert from "node:assert/strict";
import { evidenceTitle, excerpt, pageLabel } from "../src/evidence.js";

const event = { id: "chg-000004", title: "p-0218 · chg-000004", type: "text_deletion",
  location: { original: { paragraph_index: 218 }, modified: null }, after: null, regions: [] };

test("numbered labels use original IDs even when events are filtered or grouped", () => {
  assert.equal(evidenceTitle(event), "Đoạn 219 – Thay đổi số 5");
  assert.equal(evidenceTitle({...event, location: undefined}), "Đoạn 219 – Thay đổi số 5");
  assert.equal(excerpt(event, "after"), "Đã xóa");
  assert.equal(pageLabel(event, []), "Chưa xác định trang");
  assert.equal(evidenceTitle({...event, id: "fixture", title: "Mẫu"}), "Mẫu");
});

test("page numbers come from the matching document, not the aligned index", () => {
  const change = {...event, regions: [{page_id:"p",side:"original"}]};
  assert.equal(pageLabel(change, [{id:"p",original:{page_number:25}}]), "Trang 25 bản gốc");
  const location = {modified:{table_index:1,row_index:4,column_index:0}};
  assert.equal(evidenceTitle({...event,location}), "Bảng 2, hàng 5, cột 1 – Thay đổi số 5");
});
