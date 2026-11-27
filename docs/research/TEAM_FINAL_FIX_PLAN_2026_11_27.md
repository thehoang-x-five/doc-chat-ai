# Ke hoach sua vong thuc thi Agent Team

Pham vi: sua loi tren kien truc hien tai, khong tang gioi han 64.000 input token,
10.000 output token, 8 tool call va deadline 240 giay cua ca doi sanh.
Khong mo lai phat trien tinh nang hay coi task completed la bang chung chat luong.

## Doi chieu kien truc va trace

`06_chat_full_flow.puml` va `surfaces/03_agent_team_architecture.puml` mo ta
Team; `07_agent_full_flow.puml` la DAG nghien cuu P0-P3, khong phai Team.

| Nut trong flow | Van de da xac nhan | Huong sua |
| --- | --- | --- |
| start_ready -> reserve_team_budget | Lease khoi dau chi du prompt dau, khong du hai lan actor va Critic; top-up canh tranh khi worker dang chay | Du tru chu ky nguon va kiem chung truoc dispatch; lease roi nhau, hoan phan chua dung khi settle |
| create_tasks -> next_results -> lead loop | Cho ket qua dau tien roi lead goi model khi cac task con lai chua xong; finish som bi loai va lai goi model | Them lua chon all-results; finish som cho barrier truoc khi soan lai, khong doi FIRST_COMPLETED cua scheduler |
| worker review -> assistance -> repair_sources | Vong sua rieng le co gioi han nhung khong duoc du tru chung; worker co the sinh huong dan chung thay vi ket qua task | Worker tap trung ket qua duoc giao, khong chay assistance tong quat; giu Critic va gioi han repair |
| Critic -> absence gate | QA duoc Critic accept nhung gate loai paraphrase phu dinh toan nguon | Chuyen claim bi chan thanh source_quote nguyen van, giu source ID, kiem chung ban moi doc lap; khong mien kiem chung paraphrase |
| Critic preflight -> provider | Input da consume truoc output/cost/deadline check, du provider chua duoc goi | Hoan tat preflight truoc consume; giu usage that khi provider da duoc goi |

Trace J: 60.149 input token, 12 provider call; leader dung 25.518 input token,
hai task deferred o kiem chung. QA chi con cau cam tu dien gia tri 0; cau tra loi
chinh ve muc phat bi gate loai du source co cau phu dinh tuong ung. Ca nay FAIL.
So token la cumulative qua cac call, khong phai kich thuoc vector.

Khong thay bang chung loop vo han. Scheduler co bounded peer wakeup va task DAG;
source repair va citation repair co tran. Risco la hop thanh nhieu loop huu han,
prompt/schema lap lai, cung voi reserve khong du cho pha tiep theo.

## Thuc hien

- [x] Doi chieu so do, scheduler, actor loop, review, policy va trace J.
- [x] Sua admission, barrier, worker review va preflight.
- [x] Them hoi quy ngoai source san pham: all/first wait, dependency, human wait,
  Stop, budget conservation, 7 worker, quote re-review va blocked provider calls.
- [x] Chay suite lien quan tren DB rieng, khong provider that: 303/303 dat,
  source khong doi, khong skip; receipt `regression-team-architecture-cycle-final`.
- [x] Kiem tra 0 active run/span/job, restart API/agent worker va xac nhan health.
- [x] Chay lai G11 cung model va doc dap an that cua tung worker/lead: cohort
  K-ready co ba core finding dung nguon; lead gap QuotaExceededException.
  Input 40.112/64.000, khong phai cham tran token. Root FAILED, khong PASS.
- [x] Doc ket qua, cap nhat matrix E01-E14 va so do theo pham vi that.
- [x] Sua quota bi che boi loi chung: AI_QUOTA_EXCEEDED/AI_RATE_LIMITED,
  khong nuot vao refusal cua Critic/review. Hoi quy 307/307 dat, khong skip.
- [ ] Xac nhan lai end-to-end khi nha cung cap con quota. Khong auto retry.

Sau sua khong co nghia toan bo thuc nghiem da hoan tat. Sheet 05 cot M-P
phan biet NOT_RUN, PARTIAL_RETRIEVAL_ONLY, COMPONENT/DEV_ONLY va
BLOCKED_QUOTA_NOT_PASS. P0/P1/P3 va baseline QA end-to-end van can do.

## Dieu kien dat

Ba task tra dung 3 phieu/14 ngay; Loan -> Reader+Copy va Reservation -> Reader+Book;
muc phat chua quyet dinh, khong gan bang 0. Lead tong hop dung cac ket qua co
nguon, khong budget handoff, khong vuot tran hay doi model ngam. Task phu thuoc
van chay ngay khi dependency hoan tat; human clarification va Stop van fence
toan queue. Test doubles khong thay the danh gia dap an live hay benchmark lon.
