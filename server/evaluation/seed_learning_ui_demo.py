"""Opt-in, idempotent UI-only demo data. Never a benchmark or learner outcome."""
import argparse
import asyncio
import json
from datetime import datetime, timedelta
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from app.db.models import User, Workspace, WorkspaceUser, LearningGoal, LearningTask, LearningCalendarEvent, StudyQuizSet, StudyFlashcardDeck, StudyArtifact
from app.db.session import AsyncSessionLocal, async_engine

MARKER = "learning-ui-demo-v1"
NOTICE = "Dữ liệu mẫu để xem giao diện, không phải kết quả học tập hoặc thực nghiệm."


async def seed(user_id):
    ws_id = uuid5(user_id, MARKER)
    identifier = lambda key: uuid5(ws_id, key)
    now = datetime.now(ZoneInfo("Asia/Bangkok")).replace(microsecond=0)
    stamp = (now - timedelta(days=1)).isoformat()
    meta = {"demo_ui_only": True, "demo_seed": MARKER, "notice": NOTICE}
    async with AsyncSessionLocal() as db:
        user = await db.get(User, user_id)
        if not user or not user.is_active:
            raise ValueError("Choose an existing active owner")
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": str(ws_id)})
        async def add(model, key, **fields):
            item_id = ws_id if model == Workspace else identifier(key)
            if await db.get(model, item_id) is None:
                db.add(model(id=item_id, **fields))
                await db.flush()
            return item_id
        existing = await db.get(Workspace, ws_id)
        if existing and existing.owner_id != user_id:
            raise ValueError("Demo workspace owner mismatch")
        await add(Workspace, "workspace", name="Demo học tập", owner_id=user_id)
        if await db.get(WorkspaceUser, (ws_id, user_id)) is None:
            db.add(WorkspaceUser(workspace_id=ws_id, user_id=user_id, role="OWNER"))
            await db.flush()
        personal = {"workspace_id": ws_id, "user_id": user_id}
        study = {"workspace_id": ws_id, "created_by": user_id, "source_mode": "manual", "document_ids": [], "source_chunks_json": []}
        for index, (title, minutes) in enumerate([("[Demo] Nắm vững kiến thức RAG", 30), ("[Demo] Ôn Python và phân tích dữ liệu", 20)]):
            await add(LearningGoal, f"goal-{index}", **personal, title=title, available_minutes_per_day=minutes, target_at=now + timedelta(days=7 + index * 3), constraints_json=meta)
        questions = [{"id": f"q{i}", "question": question, "options": choices, "correct_index": answer, "explanation": explanation} for i, (question, choices, answer, explanation) in enumerate([
            ("RAG bổ sung điều gì cho mô hình?", ["Ngữ cảnh truy xuất", "Mọi dữ liệu Internet", "Mật khẩu", "Bộ nhớ không giới hạn"], 0, "RAG bổ sung ngữ cảnh được truy xuất."),
            ("Embedding biểu diễn nội dung bằng gì?", ["Vector", "Mật khẩu", "Tên tệp", "Màu sắc"], 0, "Embedding là biểu diễn vector."),
            ("Chunking dùng để làm gì?", ["Chia nhỏ nội dung", "Xóa nguồn", "Tăng quyền", "Bỏ kiểm chứng"], 0, "Chunking chia nội dung thành các đơn vị truy xuất."),
            ("Có trích dẫn đồng nghĩa câu trả lời luôn đúng?", ["Không", "Có"], 0, "Cần đối chiếu nội dung với nguồn."),
        ])]
        quiz = await add(StudyQuizSet, "quiz", **study, title="[Demo] Ôn tập nền tảng RAG", questions_json=questions,
            best_score=3, last_score=3, last_total=4, meta_json={**meta, "attempts": [{"score": 3, "total": 4, "completed_at": stamp, "synthetic": True}]})
        await add(StudyQuizSet, "quiz-new", **study, title="[Demo] Kiểm tra kiến thức Python", questions_json=questions[:2], meta_json=meta)
        deck = await add(StudyFlashcardDeck, "cards", **study, title="[Demo] Thẻ ghi nhớ RAG", meta_json=meta, cards_json=[
            {"id": "c1", "front": "RAG là gì?", "back": "Sinh câu trả lời có bổ sung ngữ cảnh truy xuất.", "status": "known", "last_reviewed_at": stamp, "next_review_at": (now + timedelta(days=3)).isoformat()},
            {"id": "c2", "front": "Embedding là gì?", "back": "Biểu diễn vector của nội dung.", "status": "review", "last_reviewed_at": stamp, "next_review_at": (now - timedelta(hours=1)).isoformat()},
            {"id": "c3", "front": "Chunk là gì?", "back": "Một phần nội dung phục vụ truy xuất.", "status": "new"},
        ])
        payload = {
            "sections": [{"title": "[Demo] Học liệu RAG", "body": NOTICE, "items": ["Chia đoạn", "Biểu diễn vector", "Truy xuất và kiểm chứng"]}],
            "nodes": [{"id": "root", "label": "RAG"}, {"id": "chunk", "parent_id": "root", "label": "Chia đoạn"}, {"id": "retrieve", "parent_id": "root", "label": "Truy xuất"}],
            "columns": [{"id": "one", "title": "Cần ôn", "cards": ["Embedding", "Chunking"]}, {"id": "two", "title": "Thực hành", "cards": ["Truy xuất và kiểm chứng"]}],
            "explanations": [{"question": "Vì sao cần kiểm chứng nguồn?", "answer": "Để đối chiếu kết luận với bằng chứng.", "hint": "Kiểm tra từng nhận định.", "explanation": "Trích dẫn không tự bảo đảm tính đúng."}],
            "case": {"context": [{"title": "Bối cảnh", "body": "Một hệ thống trả lời không khớp nguồn."}], "tasks": [{"title": "Phân tích", "body": "Nêu các bước đối chiếu bằng chứng."}], "hints": [], "rubric": [{"title": "Nguồn", "body": "Có đối chiếu nhận định với nguồn."}]},
            "study_schedule": {"total_minutes": 60, "days": [{"title": "Ngày 1", "objective": "Ôn RAG", "duration_minutes": 30, "tasks": [{"label": "Quiz", "text": "Làm bài nền tảng RAG"}]}, {"title": "Ngày 2", "objective": "Thực hành", "duration_minutes": 30, "tasks": [{"label": "Case", "text": "Đối chiếu bằng chứng"}]}]},
            "exam_outline": {"total_weight": 100, "topics": [{"title": "RAG", "priority": "high", "weight_percent": 100, "knowledge": "Chunk, embedding, retrieval", "common_errors": "Tin nguồn không đối chiếu", "mastery_check": "Giải thích được chuỗi xử lý"}]},
            "annotations": [{"id": "1", "title": "Bằng chứng", "excerpt": "Truy xuất cung cấp ngữ cảnh.", "annotation": NOTICE, "question": "Ngữ cảnh có hỗ trợ kết luận không?"}],
            "comparison": {"headers": ["Tiêu chí", "Tìm từ khóa", "Tìm ngữ nghĩa"], "rows": [{"criterion": "Biểu diễn", "values": ["Từ khóa", "Vector"]}]},
            "podcast": {"speakers": [{"slot": 0, "name": "Trợ giảng", "role": "Giải thích"}, {"slot": 1, "name": "Người học", "role": "Đặt câu hỏi"}], "turns": [{"speaker": 0, "speaker_name": "Trợ giảng", "text": "Đây là kịch bản mẫu. RAG dùng ngữ cảnh truy xuất để hỗ trợ trả lời."}, {"speaker": 1, "speaker_name": "Người học", "text": "Mình sẽ kiểm tra nội dung với nguồn."}]},
            "lesson_video": {"total_seconds": 60, "scenes": [{"number": 1, "title": "[Demo] Truy xuất ngữ cảnh", "duration_seconds": 60, "narration": NOTICE, "message": "Đối chiếu bằng chứng"}]},
            "exam": {"duration_minutes": 15, "questions": [{"id": "q1", "number": 1, "type": "multiple_choice", "title": "RAG bổ sung gì?", "options": [{"key": "A", "text": "Ngữ cảnh truy xuất"}, {"key": "B", "text": "Đáp án luôn đúng"}], "correct_option": "A"}]},
        }
        labels = {"summary": "Tóm tắt RAG", "study_guide": "Sổ tay RAG", "key_concepts": "Khái niệm chính", "faq": "Câu hỏi thường gặp", "mock_exam": "Đề luyện tập", "case_study": "Tình huống kiểm chứng", "mind_map": "Sơ đồ RAG", "canvas_board": "Bảng kiến thức", "compare_sources": "So sánh truy xuất", "annotated_reading": "Chú thích nội dung", "study_plan": "Kế hoạch hai buổi", "audio_script": "Kịch bản podcast", "exam_outline": "Đề cương ôn tập", "five_min_lesson": "Kịch bản bài giảng (chưa xuất media)"}
        for index, (kind, label) in enumerate(labels.items()):
            progress = {"study_status": {"status": "in_progress", "updated_at": stamp}} if index in [1, 5] else {}
            await add(StudyArtifact, kind, **study, title="[Demo] " + label, artifact_type=kind,
                content_markdown=f"# {label}\n\n> {NOTICE}\n\n## Nội dung\n\n- Chia đoạn tài liệu.\n- Biểu diễn vector và truy xuất.\n- Kiểm chứng câu trả lời với nguồn.\n", meta_json={**meta, "render_payload": payload, **progress})
        for index, (title, status, day, link_kind, link_id) in enumerate([
            ("Ôn nền tảng RAG", "todo", 0, "quiz", quiz), ("Luyện thẻ Embedding", "doing", 0, "flashcards", deck),
            ("Đối chiếu nguồn trong Case", "todo", 1, "artifact", identifier("case_study")), ("Đọc phần chia đoạn", "done", -1, "artifact", identifier("summary")),
        ]):
            task_id = await add(LearningTask, f"task-{index}", **personal, title="[Demo] " + title, notes=NOTICE, status=status, due_date=(now + timedelta(days=day)).date(), archived=False, link_kind=link_kind, link_id=link_id, version=1)
            start = (now + timedelta(days=day)).replace(hour=19 + (index % 2), minute=0, second=0)
            await add(LearningCalendarEvent, f"event-{index}", **personal, title="[Demo] " + title, notes=NOTICE, start=start.isoformat(), end=(start + timedelta(minutes=30)).isoformat(), tzid="Asia/Bangkok", all_day=False, rrule="FREQ=WEEKLY;COUNT=4" if index == 1 else None, reminders=[], excluded_keys=[], task_id=task_id, version=1)
        await db.commit()
        print(json.dumps({"workspace_id": str(ws_id), "name": "Demo học tập", "owner_name": user.full_name, "synthetic": True, "notice": NOTICE, "goals": 2, "quiz_sets": 2, "flashcard_decks": 1, "artifacts": 14, "tasks": 4, "events": 4, "ai_calls": 0}, ensure_ascii=False))
    await async_engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", type=UUID, required=True)
    args = parser.parse_args()
    asyncio.run(seed(args.user_id))
