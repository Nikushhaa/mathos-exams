"""UI smoke test through the dev bridge in headless Chromium.

Skipped automatically when Playwright/Chromium is not installed.
"""

import threading

from mathos.api import Api

import pytest

playwright = pytest.importorskip("playwright.sync_api")

ROUTES = ["/home", "/learn", "/learn/fractions", "/formulas", "/formulas?cat=geometry", "/formulas/quadratic-formula",
          "/formulas/trig-values", "/formulas/absolute-value", "/search", "/search?q=sin%2030", "/search?q=zzzz",
          "/settings", "/achievements", "/practice", "/practice?topic=fractions", "/progress", "/progress?range=all", "/mistakes", "/mistakes?status=all", "/daily", "/review", "/exam"]


@pytest.fixture()
def server(api, app):
    from mathos.devserver import make_server

    # the math tests open the app straight into mathematics; the chooser has its own tests
    api.save_settings({"ask_subject_on_start": False})
    srv = make_server(api, app.paths.ui_dir)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture()
def browser():
    with playwright.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as exc:  # browser binaries not installed
            pytest.skip(f"chromium unavailable: {exc}")
        yield b
        b.close()


def _page(browser, errors):
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    page.on("pageerror", lambda e: errors.append(f"{e} @ {e.stack}"))
    page.on("console", lambda m: m.type == "error" and errors.append(f"{m.text} @ {m.location}"))
    return page


def test_onboarding_creates_profile(server, browser, app):
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html")
    page.wait_for_selector(".welcome-card")
    page.click("button[type=submit]")                      # empty name → Georgian error, no profile
    page.wait_for_function("document.querySelector('.form-error').textContent.length > 0")
    assert not app.profile.exists()
    page.fill("#name", "ნიკუშა")
    page.click("[data-goal='15']")
    page.click("button[type=submit]")
    page.wait_for_selector(".subject-grid")                 # Phase 13: pick a subject after onboarding
    page.click("button.subject-card[data-subject=math]")
    page.wait_for_selector(".greeting")
    assert "ნიკუშა" in page.inner_text(".greeting h1")
    assert app.profile.summary()["daily_goal"] == 15
    assert errors == []


def test_all_routes_render_without_errors(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    for route in ROUTES:
        page.goto(f"{server}/index.html#{route}")
        page.wait_for_selector(".view", timeout=5000)
        assert page.locator(".view .notice.is-error").count() == 0, route
    # formula card renders KaTeX and is logged as studied
    page.goto(f"{server}/index.html#/formulas/triangle-area")
    page.wait_for_selector(".formula-hero .katex")
    assert page.locator(".step").count() >= 3
    page.wait_for_timeout(300)
    assert app.dashboard.continue_item()["id"] == "triangle-area"
    # search → Enter navigates
    page.fill(".search input", "პითაგორას თეორემა")
    page.wait_for_selector(".sr-item")
    page.keyboard.press("Enter")
    page.wait_for_function("location.hash === '#/formulas/pythagorean-theorem'")
    assert errors == []


def test_every_formula_latex_renders_without_katex_errors(server, browser, app):
    """All LaTeX in every card (formula, symbols, all examples, mistakes, review) must typeset."""
    app.profile.create("ნ", 10)
    page = _page(browser, [])
    page.goto(f"{server}/index.html#/home")
    page.wait_for_selector(".greeting")
    bad = page.evaluate("""async () => {
        const call = async (name, ...args) => (await (await fetch('/api/' + name, {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({args})})).json()).data;
        const problems = [];
        const check = (id, latex) => {
            if (!latex) return;
            try { katex.renderToString(latex, {throwOnError: true, strict: 'ignore'}); }
            catch (e) { problems.push(id + ': ' + latex + ' → ' + e.message); }
        };
        for (const f of await call('list_formulas')) {
            const card = await call('get_formula', f.id);
            check(f.id, card.latex);
            card.symbols.forEach((s) => check(f.id + '/symbol', s.symbol_latex));
            for (const [lvl, ex] of Object.entries(card.examples)) {
                ex.given.forEach((g) => check(`${f.id}/${lvl}/given`, g));
                check(`${f.id}/${lvl}/find`, ex.find);
                check(`${f.id}/${lvl}/answer`, ex.answer_latex);
                ex.steps.forEach((s, i) => check(`${f.id}/${lvl}/step${i + 1}`, s.latex));
            }
            card.common_mistakes.forEach((m) => check(f.id + '/mistake', m.wrong_latex));
            check(f.id + '/review', card.review.prompt_latex);
            check(f.id + '/review', card.review.answer_latex);
        }
        return problems;
    }""")
    assert bad == []


def test_settings_export_and_reset_flow(server, browser, app, tmp_path, monkeypatch):
    monkeypatch.setattr("mathos.api._documents_dir", lambda: tmp_path)
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/settings")
    page.wait_for_selector("#pname")
    page.fill("#goal", "25")
    page.click("text=შენახვა >> nth=0")
    page.wait_for_selector(".toast")
    assert app.profile.summary()["daily_goal"] == 25
    page.click("text=პროგრესის ექსპორტი")
    page.wait_for_function("[...document.querySelectorAll('.toast')].some(t => t.textContent.includes('.json'))")
    assert list(tmp_path.glob("math_profile_backup_*.json"))
    page.fill("#confirm-reset", "წაშლა")
    page.click("button.btn-danger")
    page.wait_for_selector(".welcome-card")             # app returns to onboarding
    assert not app.profile.exists()
    assert errors == []


def test_library_filters_and_search_page(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/formulas")
    page.wait_for_selector(".formula-tile")
    total = page.locator(".formula-tile").count()
    assert total == len(app.content.formulas) >= 60
    page.click("a.filter-chip[href='#/formulas?cat=trigonometry']")
    page.wait_for_function("location.hash === '#/formulas?cat=trigonometry'")
    page.wait_for_selector(".formula-tile")
    trig = page.locator(".formula-tile").count()
    assert 0 < trig < total
    page.fill(".library-filter", "კოსინუს")
    page.wait_for_timeout(100)
    titles = page.locator(".formula-tile h3").all_inner_texts()
    assert "კოსინუსების თეორემა" in titles and len(titles) < trig
    # global search → Enter without choosing → full results page
    page.fill(".search input", "ფართობი")
    page.wait_for_selector(".sr-item")
    page.click(".sr-all")
    page.wait_for_selector(".search-group")
    assert page.locator(".search-hit").count() >= 5
    assert errors == []


def test_every_generated_problem_latex_renders(server, browser, app):
    """Prompts, answers, solution steps and hints of every generator × difficulty typeset in KaTeX."""
    from mathos.generators import all_generators

    latex = []
    for gid, g in sorted(all_generators().items()):
        for d in range(1, 7):
            for seed in (1, 2, 3):
                p = g.generate(seed, d)
                tag = f"{gid}/d{d}/s{seed}"
                latex += [(tag + "/prompt", p.prompt_latex), (tag + "/answer", p.answer_latex)]
                latex += [(f"{tag}/step{i + 1}", s.latex) for i, s in enumerate(p.steps)]
                latex += [(f"{tag}/hint{i + 1}", s.latex) for i, s in enumerate(p.hints)]
    latex = [(k, v) for k, v in latex if v]
    page = _page(browser, [])
    page.goto(f"{server}/index.html")
    page.wait_for_function("window.katex !== undefined")
    bad = page.evaluate("""(items) => {
        const out = [];
        for (const [id, tex] of items) {
            try { katex.renderToString(tex, {throwOnError: true, strict: 'ignore', displayMode: true}); }
            catch (e) { out.push(id + ': ' + tex + ' → ' + e.message); }
        }
        return out;
    }""", latex)
    assert len(latex) > 3000
    assert bad == []


def test_practice_flow(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/learn/linear-equations")
    page.click("a.btn-primary:has-text('ივარჯიშე')")
    page.wait_for_selector(".diff-grid")
    assert page.locator(".pick[aria-pressed='true']").inner_text().startswith("წრფივი")
    page.click(".diff >> nth=2")                                   # difficulty 2
    page.click(".segmented >> nth=1 >> text=5")                     # 5 problems
    page.click("text=ვარჯიშის დაწყება")
    page.wait_for_selector(".problem-card .katex")
    session = next(iter(app.exercises._live.values()))
    assert len(session.slots) == 5 and session.slots[0].difficulty == 2

    # unreadable input → Georgian message, nothing recorded
    page.fill("#answer", "??")
    page.click("text=შემოწმება")
    page.wait_for_selector(".answer-feedback .is-warn")
    assert app.repos.attempts.totals()["attempted"] == 0

    # live preview + a hint
    page.fill("#answer", "3/4")
    page.wait_for_selector(".answer-preview .katex")
    page.click("button:has-text('მინიშნება')")
    page.wait_for_selector(".hint")

    # correct answer
    page.fill("#answer", session.slots[0].problem.answer.value)
    page.press("#answer", "Enter")
    page.wait_for_selector(".result.is-right")
    assert page.locator(".result .sol-step").count() >= 2
    assert app.repos.attempts.totals() == {"attempted": 1, "correct": 1, "incorrect": 0}

    # wrong answer on the next one shows the explanation
    page.click(".next-btn")
    page.wait_for_selector("#answer:not([disabled])")
    page.fill("#answer", "123456")
    page.click("text=შემოწმება")
    page.wait_for_selector(".result.is-wrong")
    assert "არასწორია" in page.inner_text(".verdict")
    # after a mistake the solution unfolds step by step, and the exam write-up is one click away
    assert page.locator(".result .sol-step").count() == 1
    page.click(".step-more")
    assert page.locator(".result .sol-step").count() == 2
    page.click("text=ყველა ნაბიჯის ჩვენება")
    assert page.locator(".step-controls").is_hidden()
    page.click("button.seg:has-text('ეროვნული გამოცდის ჩანაწერი')")
    page.wait_for_selector(".writeup")
    labels = page.locator(".wu-label").all_inner_texts()
    assert labels == ["მოცემულია:", "საპოვნელია:", "ფორმულა:", "ამოხსნა:", "პასუხი:"]

    # reveal (two clicks: confirm), then finish the rest
    for _ in range(3):
        page.click(".next-btn")
        page.wait_for_selector("#answer:not([disabled])")
        page.click("button:has-text('ამოხსნის ნახვა')")
        page.click("button:has-text('დარწმუნებული ხარ')")
        page.wait_for_selector(".result.is-info")
    page.click(".next-btn")
    page.wait_for_selector(".summary")
    assert "1/5" in page.inner_text(".summary-stats")
    assert page.locator(".dots i.is-revealed").count() == 3
    assert errors == []


def test_mistake_notebook_flow(server, browser, app, api):
    import sympy as sp
    app.profile.create("ნიკუშა", 10)
    sid = api.start_practice({"scope": "topic", "topic_id": "linear-equations", "difficulty": 2, "count": 1})["data"]["session_id"]
    p = app.exercises._live[sid].slots[0].problem
    api.practice_submit(sid, str(sp.sympify(p.answer.value) + 500))
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/mistakes")
    page.wait_for_selector(".mk-card")
    assert page.locator(".mk-card").count() == 1
    page.click("button:has-text('ახსნა და ამოხსნა')")
    page.wait_for_selector(".mistake-detail .sol-step")
    page.click(".mistake-detail button.seg:has-text('ეროვნული')")
    page.wait_for_selector(".mistake-detail .writeup")
    page.fill(".note-input", "ფრთხილად ნიშნებთან")
    page.wait_for_selector(".note-status:has-text('შენახულია')")
    assert app.repos.mistakes.list("all")[0]["note"] == "ფრთხილად ნიშნებთან"
    # retry the exact problem and solve it
    page.click("button:has-text('ხელახლა ამოხსნა')")
    page.wait_for_selector(".problem-card")
    retry = next(reversed(app.exercises._live.values())).slots[0].problem
    assert retry.prompt_latex == p.prompt_latex
    page.fill("#answer", retry.answer.value)
    page.press("#answer", "Enter")
    page.wait_for_selector(".result.is-right")
    assert app.repos.mistakes.count_open() == 0
    page.goto(f"{server}/index.html#/mistakes")
    page.wait_for_selector(".empty-state")
    assert "გამოსწორებულია" in page.inner_text(".empty-state h2")
    assert errors == []


def test_review_and_daily_flow(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/review")
    page.wait_for_selector(".empty-state")
    page.click("button:has-text('5 ახალი ბარათის დამატება')")
    page.wait_for_selector(".flashcard")
    assert page.locator(".grade-row").is_hidden()
    page.keyboard.press("Space")
    page.wait_for_selector(".flash-answer .katex")
    page.click(".grade.g-2")
    page.wait_for_function("document.querySelectorAll('.review-stats b')[3]?.textContent === '1'")
    assert app.reviews.reviews_done() == 1
    # dashboard shows the mission; the daily page starts a session
    page.goto(f"{server}/index.html#/home")
    page.wait_for_selector(".mission-strip")
    page.click(".mission-strip >> nth=0")
    page.wait_for_selector(".daily-hero")
    assert page.locator(".plan-row").count() >= 1
    page.click("button:has-text('დაწყება')")
    page.wait_for_selector(".problem-card")
    session = next(reversed(app.exercises._live.values()))
    assert session.config["mode"] == "daily" and len(session.slots) == 10
    assert errors == []


def test_exam_flow(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/exam")
    page.wait_for_selector(".exam-card")
    short = page.locator(".exam-card").nth(1)
    short.locator("button.btn-primary").click()
    short.locator("button.btn-primary").click()                       # confirm
    page.wait_for_selector(".exam-q")
    assert page.evaluate("document.body.classList.contains('exam-mode')")
    exam = next(reversed(app.exam._live.values()))
    q0 = exam.questions[0]
    right = next(c for c in q0.problem.choices if c["id"] == q0.problem.answer.value)
    page.click(f".exam-choice:has-text('{right['label']}')")
    page.wait_for_selector(".qbtn.is-answered")
    page.click("button:has-text('მონიშვნა')")
    page.wait_for_selector(".qbtn.is-flagged")
    open_q = next(q for q in exam.questions if q.fmt == "open")
    page.click(f".qbtn:text-is('{open_q.number if hasattr(open_q, 'number') else open_q.qid + 1}')")
    page.fill(".answer-input", open_q.problem.answer.value)
    page.wait_for_selector(".saved")
    page.click(".exam-bar button.btn-primary")
    page.click(".exam-bar button.btn-primary")                        # confirm despite unanswered
    page.wait_for_selector(".exam-hero")
    assert not page.evaluate("document.body.classList.contains('exam-mode')")
    assert page.inner_text(".exam-score b") == str(int(q0.points + open_q.points))
    page.click("button.seg:has-text('ყველა')")
    page.locator(".exam-qitem button:has-text('ამოხსნა')").first.click()
    page.wait_for_selector(".exam-qbody .sol-step")
    page.goto(f"{server}/index.html#/exam")
    page.wait_for_selector(".exam-card")
    assert page.locator(".data-table tbody tr").count() == 1
    assert errors == []


def test_calculator_shortcuts_and_accessibility(server, browser, app):
    app.profile.create("ნიკუშა", 10)
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/home")
    page.wait_for_selector(".greeting")
    assert page.locator(".skip-link").count() == 1
    page.keyboard.press("Alt+KeyC")
    page.wait_for_selector(".calc-panel:not([hidden]) .calc-input")
    page.fill(".calc-input", "sin 30 + √2·√8")
    page.press(".calc-input", "Enter")
    page.wait_for_selector(".calc-dec b:has-text('4,5')")
    assert page.locator(".calc-history li").count() == 1
    page.press(".calc-input", "Escape")
    assert page.locator(".calc-panel").is_hidden()
    # navigation shortcuts and help
    page.keyboard.press("Alt+KeyG")
    page.wait_for_selector(".stat-tiles")
    page.keyboard.press("?")
    page.wait_for_selector(".shortcuts")
    assert page.locator(".shortcuts dt").count() >= 10
    page.keyboard.press("Escape")
    assert page.locator(".shortcuts").count() == 0
    # calculator is switched off during the exam simulation
    eid = Api(app).start_exam("short")["data"]["exam_id"]
    page.goto(f"{server}/index.html#/exam/{eid}")
    page.wait_for_selector(".exam-q")
    page.click(".calc-toggle")
    page.wait_for_selector(".calc-blocked:not([hidden])")
    assert page.locator(".calc-input").is_hidden()
    assert errors == []


# ------------------------------------------------------------ Phase 13: subjects + Georgian
KA_ROUTES = ["/ka", "/ka/language", "/ka/literature", "/ka/literature?tab=terms", "/ka/literature?kind=poem",
             "/ka/work/vepkhistkaosani", "/ka/work/sibrdzne-sitsruisa", "/ka/work/achrdili", "/ka/author/vazha-pshavela",
             "/ka/work/igi", "/ka/work/shelotsva-radiot", "/ka/author/galaktion-tabidze",
             "/ka/term/%E1%83%9B%E1%83%94%E1%83%A2%E1%83%90%E1%83%A4%E1%83%9D%E1%83%A0%E1%83%90",
             "/ka/read/merani", "/ka/read/vepkhistkaosani", "/ka/read/igi",
             "/ka/exam-format", "/ka/practice", "/ka/practice?scope=mistakes", "/ka/practice?work=merani", "/ka/language/morphology-2", "/ka/language/punctuation-2",
             "/ka/language-practice", "/ka/language-practice?topic=syntax-5", "/ka/language-practice?section=lexicology",
             "/ka/language-practice?scope=mistakes", "/ka/editing", "/ka/editing/ekskursia", "/ka/editing/tserili", "/ka/reading", "/ka/reading/vepkhistkaosani-nadiroba", "/ka/reading/merani", "/ka/essay", "/ka/exam", "/ka/progress", "/ka/soon/exam",
             "/search?q=%E1%83%9B%E1%83%94%E1%83%A0%E1%83%90%E1%83%9C%E1%83%98", "/settings", "/achievements"]


def test_subject_chooser_on_start_and_switching(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.save_settings({"ask_subject_on_start": True})
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html")
    page.wait_for_selector(".subject-grid")
    cards = page.locator(".subject-card")
    assert cards.count() == 6
    assert page.locator("button.subject-card").count() == 6          # every subject can be opened now
    assert "ნიკუშა" in page.inner_text(".chooser h1")
    page.click("button.subject-card[data-subject=georgian]")
    page.wait_for_selector(".ka-exam-bar")
    assert page.evaluate("location.hash") == "#/ka"
    assert app.settings.subject == "georgian"
    assert page.inner_text(".subject-switch span") == "ქართული"
    assert page.locator(".calc-panel").count() == 0                   # no calculator outside mathematics
    # back to mathematics from the sidebar
    page.click(".subject-switch")
    page.wait_for_selector(".subject-grid")
    page.click("button.subject-card[data-subject=math]")
    page.wait_for_selector(".greeting")
    assert app.settings.subject == "math"
    # with the question switched off the last subject opens directly
    api.select_subject("georgian")
    api.save_settings({"ask_subject_on_start": False})
    page.goto(f"{server}/index.html")
    page.wait_for_selector(".ka-exam-bar")
    # an old math bookmark while Georgian is open goes to the Georgian home
    page.goto(f"{server}/index.html#/formulas")
    page.reload()
    page.wait_for_selector(".ka-exam-bar")
    assert errors == []


def test_georgian_routes_render_without_errors(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka")
    page.wait_for_selector(".ka-exam-bar")
    for route in KA_ROUTES:
        page.evaluate(f"location.hash = '#{route}'")
        page.wait_for_timeout(250)
        assert page.locator("main .notice.is-error").count() == 0, route
        text = page.inner_text("main")
        assert "მოულოდნელი შეცდომა" not in text and "[object" not in text, route
    page.evaluate("location.hash = '#/ka/literature'")
    page.wait_for_selector(".ka-author")
    assert page.locator(".ka-author").count() == 27
    assert page.locator(".ka-work").count() == 66
    page.click(".chip-pick[data-kind=novel]")
    assert page.locator(".ka-work").count() == 2
    page.fill(".ka-toolbar input", "ბარათაშვილი")
    assert page.locator(".ka-author").count() == 0                    # no novel by Baratashvili
    page.click(".chip-pick[data-kind=all]")
    assert page.locator(".ka-work").count() == 9
    # top-bar search finds Georgian works and opens them
    page.fill(".search input", "მერანი")
    page.wait_for_selector(".sr-item")
    page.keyboard.press("Enter")
    page.wait_for_function("location.hash === '#/ka/work/merani'")
    page.wait_for_selector(".crumbs")
    assert page.locator(".nav-link[aria-current=page]").inner_text() == "ლიტერატურა"
    # shortcut list matches the subject
    page.keyboard.press("?")
    assert "ლიტერატურა" in page.inner_text(".shortcuts") and "ფორმულები" not in page.inner_text(".shortcuts")
    assert errors == []


# ------------------------------------------------------------ Phase 14: Georgian cards + reader
def test_georgian_cards_and_reader(server, browser, app, api, tmp_path):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/work/aluda-qetelauri")
    page.wait_for_selector(".ka-quote")
    text = page.inner_text("main")
    for heading in ("მოკლე შინაარსი", "პერსონაჟები", "თემა", "იდეა", "მხატვრული თავისებურებები", "გამოცდისთვის"):
        assert heading in text
    assert "მარჯვენას არ სჭრის მუცალსა" in text
    # the reader: bundled text, search highlights, font size
    page.click(".ka-work-head .btn-primary")
    page.wait_for_selector(".ka-reader-text .ka-verse")
    assert "ვიკიწყარო" in page.inner_text(".ka-reader-source")
    page.fill(".ka-reader-tools input[type=search]", "მუცალ")
    page.wait_for_selector(".ka-reader-text mark")
    assert int(page.inner_text("p.hint[role=status]").split(":")[1]) > 5
    page.click("button[aria-label='შრიფტის გაზრდა']")
    assert page.eval_on_selector(".ka-reader-text", "el => el.style.fontSize") == "20px"
    # a work under copyright: no text, the student adds their own file
    page.goto(f"{server}/index.html#/ka/read/igi")
    page.wait_for_selector(".panel-quiet")
    assert "70 წელი" in page.inner_text("main")
    own = tmp_path / "igi.md"
    own.write_text("---\ntitle: იგი\n---\n\nიგი სხვებს არ ჰგავდა.\n\nმეორე აბზაცი", encoding="utf-8")
    page.set_input_files(".ka-reader-tools input[type=file]", str(own))
    page.wait_for_selector(".ka-reader-text .ka-verse")
    assert "იგი სხვებს არ ჰგავდა." in page.inner_text(".ka-reader-text")
    assert (app.paths.texts_dir / "georgian" / "igi.md").is_file()
    page.once("dialog", lambda d: d.accept())
    page.click(".ka-reader-tools .btn-ghost")
    page.wait_for_selector(".panel-quiet")
    assert not (app.paths.texts_dir / "georgian" / "igi.md").exists()
    # a term card
    page.goto(f"{server}/index.html#/ka/literature?tab=terms")
    page.wait_for_selector("dl.ka-defs")
    assert page.locator("dl.ka-defs dt").count() == 67
    assert errors == []


# ------------------------------------------------------------ Phase 15: Georgian literature practice
def test_georgian_practice_flow(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/work/merani")
    page.wait_for_selector(".ka-test-btn")
    page.click(".ka-test-btn")
    page.wait_for_selector(".pick[aria-pressed=true]")
    assert "მერანი" in page.inner_text(".pick[aria-pressed=true]")
    page.click(".seg >> text=5")
    page.click("button.btn-lg")
    page.wait_for_selector(".ka-choices")
    quiz = app.georgian.quiz.questions
    for i in range(5):
        page.wait_for_selector(".ka-choices .exam-choice:not([disabled])")
        st = api.ka_practice_state(int(page.evaluate("location.hash.split('/').pop()")))["data"]
        right = st["question"]["options"].index(quiz[st["question"]["id"]].answer_ka)
        choice = right if i % 2 == 0 else (right + 1) % 4
        page.keyboard.press(str(choice + 1))                       # keys 1–4 pick an answer
        page.wait_for_selector(".result")
        assert page.locator(".exam-choice.is-right").count() == 1
        assert page.locator(".exam-choice.is-wrong").count() == (0 if choice == right else 1)
        page.click(".next-btn")
    page.wait_for_selector(".summary")
    assert "3 / 5" in page.inner_text(".summary-stats")
    assert page.locator(".ka-works .ka-work").count() == 1                # review „მერანი“
    page.click("text=ჩემი შეცდომები")
    page.wait_for_selector(".seg[aria-pressed=true]")
    assert "ჩემი შეცდომები · 2" in page.inner_text(".seg[aria-pressed=true]")
    page.goto(f"{server}/index.html#/ka")
    page.wait_for_selector(".ka-home-practice")
    assert "3 / " in page.inner_text(".ka-home-practice") or "ნასწავლი: 3" in page.inner_text(".ka-home-practice")
    assert errors == []


def test_georgian_language_flow(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/language")
    page.wait_for_selector(".ka-lang-topic")
    page.click("a[href='#/ka/language/morphology-2']")
    page.wait_for_selector(".ka-rules")
    assert "უკეთესი" in page.inner_text(".ka-rules")
    page.click(".ka-work-head .btn-primary")                                # "სავარჯიშო (N)"
    page.wait_for_selector(".pick[aria-pressed=true]")
    assert "ზედსართავი" in page.inner_text(".pick[aria-pressed=true]")
    assert "[object" not in page.inner_text(".setup-scope")
    page.click("button.btn-lg")
    page.wait_for_selector(".ka-choices")
    assert "/ka/language-practice/" in page.url
    assert "ენის სავარჯიშოები" in page.inner_text("[aria-current=page]")
    quiz = app.georgian.quiz.questions
    total = app.georgian.lang.topics["morphology-2"]["exercise_count"]
    for i in range(total):
        page.wait_for_selector(".ka-choices .exam-choice:not([disabled])")
        st = api.ka_practice_state(int(page.evaluate("location.hash.split('/').pop()")))["data"]
        right = st["question"]["options"].index(quiz[st["question"]["id"]].answer_ka)
        choice = right if i else (right + 1) % len(st["question"]["options"])
        page.keyboard.press(str(choice + 1))
        page.wait_for_selector(".result")
        assert page.locator(".result a[href='#/ka/language/morphology-2']").count() == 1   # "წესი"
        page.click(".next-btn")
    page.wait_for_selector(".summary")
    assert f"{total - 1} / {total}" in page.inner_text(".summary-stats")
    assert page.locator(".ka-works a[href='#/ka/language/morphology-2']").count() == 1
    page.click(".summary .result-actions >> text=ჩემი შეცდომები")
    page.wait_for_selector(".seg[aria-pressed=true]")
    assert "ჩემი შეცდომები · 1" in page.inner_text(".seg[aria-pressed=true]")
    assert "/ka/language-practice" in page.url
    page.goto(f"{server}/index.html#/ka")
    page.wait_for_selector(".ka-home-practice")
    assert "შეცდომები ენაში · 1" in page.inner_text(".ka-home-practice")
    assert errors == []


def test_georgian_editing_flow(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/soon/editing")                   # the old placeholder now redirects
    page.wait_for_selector(".ka-edit-card")
    page.click("a[href='#/ka/editing/ekskursia']")
    page.wait_for_selector(".ka-edit-area")
    t = app.georgian.editing.texts["ekskursia"]
    assert page.input_value(".ka-edit-area") == t.wrong_ka
    page.click("text=მინიშნება")
    assert "12 შეცდომაა" in page.inner_text(".ka-edit-hint")
    fixed = t.wrong_ka.replace("მევიდა", "მოვიდა").replace("ამიტომ", "ამიტომაც")
    page.fill(".ka-edit-area", fixed)
    page.keyboard.press("Control+Enter")
    page.wait_for_selector(".ka-edit-summary")
    assert "1 / 12" in page.inner_text(".ka-edit-summary .ka-practice-stats")
    assert page.locator("mark.ka-fix.is-ok").count() == 1 and page.locator("mark.ka-fix.is-miss").count() == 11
    assert "ამიტომაც" in page.inner_text(".ka-edit-extras")
    assert page.locator(".ka-edit-errors a[href='#/ka/language/morphology-6']").count() >= 1
    # exam mode: empty field, the text is shown above; switching is blocked while there is unsaved work
    page.click(".seg >> text=გამოცდის რეჟიმი")
    assert page.input_value(".ka-edit-area") == fixed
    page.click("button:has-text('თავიდან')")
    page.click(".seg >> text=გამოცდის რეჟიმი")
    assert page.input_value(".ka-edit-area") == ""
    assert page.is_visible(".ka-edit-original")
    page.fill(".ka-edit-area", t.right_ka)
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".ka-edit-summary")
    assert "12 / 12" in page.inner_text(".ka-edit-summary .ka-practice-stats")
    assert api.ka_editing_history("ekskursia")["data"][0]["mode"] == "exam"
    page.goto(f"{server}/index.html#/ka/editing")
    page.wait_for_selector(".ka-edit-card")
    assert "საუკეთესო: 12 / 12" in page.inner_text("a[href='#/ka/editing/ekskursia']")
    page.goto(f"{server}/index.html#/ka")
    page.wait_for_selector(".ka-home-practice")
    assert "1 / 12" in page.inner_text(".ka-home-practice")
    assert errors == []


def test_georgian_reading_flow(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/reading")
    page.wait_for_selector(".ka-read-card")
    page.click("a[href='#/ka/reading/merani']")
    page.wait_for_selector(".ka-read-q")
    s = app.georgian.reading.sets["merani"]
    assert "მერანი" in page.inner_text(".ka-read-passage")
    for q in s.questions:                                  # all right except the first one
        target = q.wrong_ka[0] if q.n == 1 else q.answer_ka
        page.locator(f"#q-{q.n} .exam-choice", has_text=target).first.click()
    assert f"{len(s.questions)} / {len(s.questions)}" in page.inner_text(".ka-read-submit")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".ka-edit-summary")
    total = len(s.questions)
    assert f"{total - 1} / {total}" in page.inner_text(".ka-edit-summary .ka-practice-stats")
    assert page.locator(".ka-read-q.is-miss").count() == 1 and page.locator(".ka-read-q.is-ok").count() == total - 1
    assert page.locator(".ka-read-passage mark.ka-ev").count() >= total - 1           # evidence highlighted
    assert page.is_hidden(".ka-read-submit")
    page.click("button:has-text('თავიდან')")
    page.wait_for_selector(".ka-read-submit:not([hidden])")
    assert page.locator(".ka-read-q.is-ok").count() == 0 and page.locator("mark.ka-ev").count() == 0
    page.goto(f"{server}/index.html#/ka")
    page.wait_for_selector(".ka-home-practice")
    assert "0 / 7" in page.inner_text(".ka-home-practice")
    assert errors == []


def test_georgian_essay_flow(server, browser, app, api):
    import json as _json
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    crit = app.georgian.essay.criteria["criteria"]
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/soon/essay")                      # old placeholder redirects
    page.wait_for_selector(".ka-essay-card")
    page.locator(".ka-essay-card", has_text="მერანი").locator("button").click()
    page.wait_for_selector(".ka-essay-area")
    assert "მირბის" in page.inner_text(".ka-essay-passage")
    text = ("ბარათაშვილის ლექსში „მერანი“ ლირიკული გმირი ბედს ებრძვის და არ ნებდება.\n"
            + "მერანი მას ბედის სამძღვარს გადაატარებს, ხოლო შავი ყორანი ავი ბედის სიმბოლოა. " * 12 + "\n"
            + "დღეს ეს საკითხი აქტუალურია, რადგან თანამედროვე ადამიანიც ხშირად ებრძვის სირთულეებს. " * 3 + "\n"
            + "დასკვნის სახით, ბრძოლა ამაო არ არის, თუ მომავალ თაობას გზას გაუადვილებს.")
    page.fill(".ka-essay-area", text)
    assert "სიტყვა" in page.inner_text(".ka-essay-stats") and "null" not in page.inner_text(".ka-essay-bar")
    page.wait_for_selector("text=შენახულია", timeout=6000)                # autosave
    essay_id = api.ka_essay_overview()["data"]["essays"][0]["id"]
    assert api.ka_essay_get(essay_id)["data"]["text"] == text
    page.click("button:has-text('ჩაბარება')")
    page.click("button:has-text('ჩაბარება')")                             # confirm
    page.wait_for_selector(".ka-essay-criteria")
    assert "ჩაბარდა" in page.inner_text(".ka-edit-text.ka-essay-text >> xpath=..")
    assert page.locator(".ka-essay-notes li").count() >= 1
    for c in crit:
        page.click(f"input[name='crit-{c['id']}'] >> nth=0")              # the top level everywhere
    assert "34 / 34" in page.inner_text(".ka-essay-total")
    page.click(".ka-essay-criteria-box button:has-text('შენახვა')")
    page.wait_for_timeout(300)
    assert api.ka_essay_get(essay_id)["data"]["self"]["total"] == 34
    assert "პარამეტრები" in page.inner_text(".ka-essay-ai")                  # no key: link to settings

    def fake(url, headers, body, timeout):
        out = {"criteria": [{"id": c["id"], "points": 1, "comment_ka": "კომენტარი"} for c in crit], "errors": [],
               "summary_ka": "შეჯამება"}
        return 200, _json.dumps({"content": [{"type": "text", "text": _json.dumps(out, ensure_ascii=False)}]}).encode()
    page.goto(f"{server}/index.html#/settings")
    page.wait_for_selector("#ai-settings")
    page.fill("#ai-key", "sk-ant-api03-" + "z" * 40)
    page.click("#ai-settings button:has-text('შენახვა')")
    page.wait_for_selector("#ai-settings code")
    app.ka_essay.reviewer.transport = fake
    page.goto(f"{server}/index.html#/ka/essay/{essay_id}")
    page.wait_for_selector(".ka-essay-ai")
    page.click(".ka-essay-ai button")
    page.wait_for_selector(".ka-essay-ai-table")
    assert "10 / 34" in page.inner_text(".ka-essay-ai") and "34 / 34" in page.inner_text(".ka-essay-ai")
    page.goto(f"{server}/index.html#/ka/essay")
    page.wait_for_selector(".ka-essay-row")
    assert "AI: 10 / 34" in page.inner_text(".ka-essay-row") and "თვითშეფასება: 34 / 34" in page.inner_text(".ka-essay-row")
    assert errors == []


def test_georgian_exam_flow(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("georgian")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ka/soon/exam")                       # old placeholder redirects
    page.wait_for_selector(".ka-exam-part")
    page.click("button:has-text('გამოცდის დაწყება')")
    page.wait_for_selector(".ka-exam-bar")
    eid = int(page.evaluate("location.hash.split('/').pop()"))
    x = api.ka_exam_get(eid)["data"]
    t = app.georgian.editing.texts[x["editing"]["id"]]
    assert page.input_value(".ka-edit-area") == ""                        # rewrite from an empty field
    page.fill(".ka-edit-area", t.right_ka)
    page.click(".ka-exam-tabs .seg >> nth=2")                              # essay before choosing a text
    assert "II ნაწილში" in page.inner_text(".ka-exam-body")
    page.click(".ka-exam-tabs .seg >> nth=1")
    page.click(".ka-exam-text-card >> nth=1 >> button")
    s = app.georgian.reading.sets[x["texts"][1]["id"]]
    for q in s.questions[:9]:
        page.locator(".ka-read-q").nth(q.n - 1).locator(".exam-choice").filter(
            has=page.get_by_text(q.answer_ka, exact=True)).first.click()   # exact: one option can contain another
    assert "9/10" in page.inner_text(".ka-exam-tabs")
    page.click(".ka-exam-tabs .seg >> nth=2")
    page.fill(".ka-essay-area", "თხზულების ტექსტი არჩეულ ტექსტზე დაყრდნობით. " * 40)
    page.wait_for_selector("text=შენახულია", timeout=6000)                 # autosave
    assert api.ka_exam_get(eid)["data"]["state"]["reading_set"] == s.id
    page.click("button:has-text('დასრულება')")
    page.click("button:has-text('დასრულება')")
    page.wait_for_selector(".ka-exam-total")
    assert "16 / 16" in page.inner_text(".ka-practice-stats") and "9 / 10" in page.inner_text(".ka-practice-stats")
    assert "25 + ?" in page.inner_text(".ka-exam-total")
    page.click("a:has-text('თხზულების შეფასება')")
    page.wait_for_selector(".ka-essay-criteria")
    page.goto(f"{server}/index.html#/ka/progress")
    page.wait_for_selector(".ka-exam-col")
    assert page.locator(".ka-exam-col").count() == 1
    assert errors == []


EN_ROUTES = ["/en", "/en/program", "/en/program#grammar", "/en/exam-format", "/en/grammar", "/en/grammar/tenses-active",
             "/en/grammar?scope=mistakes", "/en/vocabulary", "/en/vocabulary/food", "/en/vocabulary/families",
             "/en/vocabulary/texts/plastic", "/en/reading", "/en/reading/summer-jobs", "/en/reading/mountain", "/en/use",
             "/en/use/school-trip", "/en/use/directions",
             "/en/essay", "/en/exam", "/en/progress", "/en/soon/listening",
             "/en/soon/essay",
             "/search?q=Present%20Perfect", "/settings"]


def test_english_routes_render_without_errors(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    for route in EN_ROUTES:
        page.goto(f"{server}/index.html#{route}")
        page.wait_for_selector("#main .view:not(.is-entering), #main .view", timeout=5000)
        page.wait_for_timeout(250)
        assert "გვერდის ჩატვირთვა ვერ მოხერხდა" not in page.inner_text("#main"), route
    page.goto(f"{server}/index.html#/en/program#grammar")
    page.wait_for_selector(".en-grammar")
    assert page.locator(".en-grammar > li").count() == 18
    assert "/en/program" in page.url                                       # the anchor no longer breaks routing
    assert "ინგლისური" in page.inner_text(".subject-switch")
    page.keyboard.press("Alt+E")
    page.wait_for_selector(".en-exam-bar")
    assert errors == []


def test_english_grammar_practice_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/en/grammar")
    page.wait_for_selector(".en-topic")
    assert page.locator(".en-topic").count() == 18
    assert page.locator('a.nav-link[data-path="/en/grammar"]').count() == 1
    page.click('.en-topic[data-topic="articles"]')
    page.wait_for_selector(".en-mistakes")
    assert "an hour" in page.inner_text(".en-examples")
    page.click("text=ივარჯიშე ამ საკითხზე")
    page.wait_for_selector(".en-q")
    assert "/en/grammar/session/" in page.url
    for _ in range(10):
        page.keyboard.press("1")
        page.wait_for_selector(".result .next-btn")
        assert page.locator(".exam-choice.is-right").count() == 1
        page.click(".result .next-btn")
        page.wait_for_selector(".exam-choice:not([disabled]), .summary")    # the NEW question (the old one stays until it renders)
        if page.locator(".summary").count():
            break
    page.wait_for_selector(".summary")
    assert "ვარჯიშის შედეგი" in page.inner_text(".summary")
    assert errors == []


def test_english_task4_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/en/vocabulary/texts/sleep")
    page.wait_for_selector("select.en-gap")
    assert page.locator("select.en-gap").count() == 12 and page.locator(".en-bank-word").count() == 14
    text = app.english.vocab.texts["sleep"]
    for g in text["gaps"]:
        page.select_option(f'select.en-gap[data-gap="{g["n"]}"]', g["answer"])
    assert page.locator(".en-bank-word.is-used").count() == 12
    # a word already used elsewhere cannot be chosen again
    assert page.locator('select.en-gap[data-gap="1"] option[value="reason"]').is_disabled()
    page.click("text=შემოწმება")
    page.wait_for_selector(".en-task4-result")
    assert "12 / 12" in page.inner_text(".en-task4-result")
    assert page.locator(".en-gap-wrap.is-right").count() == 12
    page.click("text=თავიდან")
    page.wait_for_selector("select.en-gap:not([disabled])")
    page.goto(f"{server}/index.html#/en/vocabulary/people")
    page.wait_for_selector(".en-words")
    page.click("text=KA → EN")
    page.wait_for_selector(".en-q-ka")
    assert "/en/vocabulary/session/" in page.url
    assert page.locator('a.nav-link[data-path="/en/vocabulary"]').count() == 1
    assert errors == []


def test_english_reading_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/en/reading/favourite-places")
    page.wait_for_selector(".en-rq")
    t = app.english.reading.texts["favourite-places"]
    for i, q in enumerate(t["questions"]):
        letter = q["answer"] if i else ("B" if q["answer"] != "B" else "C")         # the first one wrong
        page.locator(".en-rq").nth(i).locator(f'.en-opt[data-value="{letter}"]').click()
    page.click("text=შემოწმება")
    page.wait_for_selector(".en-reading-result")
    assert "7 / 8" in page.inner_text(".en-reading-result")
    assert page.locator("mark.en-evidence").count() == 8 and page.locator("mark.en-evidence.is-wrong").count() == 1
    assert "null" not in page.inner_text(".en-reading-qs")
    page.click("button:has-text('თავიდან')")
    page.wait_for_selector(".en-opt:not([disabled])")
    page.goto(f"{server}/index.html#/en/reading/mountain")
    page.wait_for_selector(".en-mc")
    assert page.locator(".en-mc").count() == 8 and page.locator(".en-para-letter").count() == 0
    assert page.locator('a.nav-link[data-path="/en/reading"]').count() == 1
    assert errors == []


def test_english_dialogue_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/en/use/cafe-job")
    page.wait_for_selector(".en-line")
    d = app.english.use.dialogues["cafe-job"]
    assert page.locator("select.en-gap").count() == 6 and page.locator(".en-bank-word").count() == 8
    for g in d["gaps"]:
        page.select_option(f'select.en-gap[data-gap="{g["n"]}"]', g["answer"])
    first = d["gaps"][0]["answer"]
    assert page.locator(f'select.en-gap[data-gap="2"] option[value="{first}"]').is_disabled()
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".en-task4-result")
    assert "6 / 6" in page.inner_text(".en-task4-result")
    page.goto(f"{server}/index.html#/en/use/new-school")
    page.wait_for_selector("select.en-gap")
    c = app.english.use.cloze["new-school"]
    for g in c["gaps"]:
        page.select_option(f'select.en-gap[data-gap="{g["n"]}"]', str((g["answer"] + (1 if g["n"] == 3 else 0)) % 4))
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".en-task4-result")
    assert "11 / 12" in page.inner_text(".en-task4-result")
    assert page.locator('.en-explain a[href="#/en/grammar/prepositions"]').count() == 1      # link to the rule
    assert "null" not in page.inner_text(".en-task4-result")
    assert errors == []


def test_english_essay_and_exam_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("english")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/en/soon/essay")                                  # old placeholder redirects
    page.wait_for_selector(".ka-essay-card")
    page.click('.ka-essay-card[data-prompt="languages"] button')
    page.wait_for_selector(".ka-essay-area")
    text = ("In my opinion, everyone should learn two foreign languages. First of all, it helps you to travel. "
            "However, it takes a lot of time. For example, I study English every day. In conclusion, it is worth it. ") * 3
    page.fill(".ka-essay-area", text)
    assert "სიტყვა" in page.inner_text(".ka-essay-stats")
    page.click("button:has-text('ჩაბარება')")
    page.click("button:has-text('ჩაბარება')")
    page.wait_for_selector(".ka-essay-notes")
    page.check('input[name="crit-fluency"][value="6"]')
    page.check('input[name="crit-accuracy"][value="7"]')
    assert "13 / 16" in page.inner_text(".ka-essay-total")
    page.click(".ka-essay-criteria-box button:has-text('შენახვა')")
    page.wait_for_timeout(300)
    page.goto(f"{server}/index.html#/en/exam")
    page.click("button:has-text('გამოცდის დაწყება')")
    page.wait_for_selector(".ka-exam-tabs")
    eid = int(page.evaluate("location.hash.split('/').pop()"))
    x = api.en_exam_get(eid)["data"]
    m = app.english.reading.texts[x["matching"]["id"]]
    for i, q in enumerate(m["questions"]):
        page.locator(".en-rq").nth(i).locator(f'.en-opt[data-value="{q["answer"]}"]').click()
    assert "8/8" in page.inner_text(".ka-exam-tabs")
    page.click('.ka-exam-tabs .seg[data-part="dialogue"]')
    d = app.english.use.dialogues[x["dialogue"]["id"]]
    for g in d["gaps"]:
        page.select_option(f'select.en-gap[data-gap="{g["n"]}"]', g["answer"])
    assert "6/6" in page.inner_text(".ka-exam-tabs")
    page.click('.ka-exam-tabs .seg[data-part="essay"]')
    page.fill(".ka-essay-area", text)
    page.click("button:has-text('დასრულება')")
    page.click("button:has-text('დასრულება')")
    page.wait_for_selector(".ka-exam-total")
    assert "14 / 46" in page.inner_text(".ka-practice-stats")
    page.goto(f"{server}/index.html#/en/progress")
    page.wait_for_selector(".ka-exam-col")
    assert page.locator('a.nav-link[data-path="/en/progress"]').count() == 1
    assert errors == []


HI_ROUTES = ["/hi", "/hi/program", "/hi/program#c11-15", "/hi/exam-format", "/hi/cards", "/hi/cards/wwii", "/hi/cards/end-xx#terms",
             "/hi/chronology", "/hi/tests", "/hi/map", "/hi/map/cold-war-europe", "/hi/event", "/hi/event/luther-1517",
             "/hi/source", "/hi/source/pharnavaz", "/hi/exam", "/hi/progress",
             "/search?q=%E1%83%91%E1%83%98%E1%83%96%E1%83%90%E1%83%9C%E1%83%A2%E1%83%98%E1%83%90", "/settings"]


def test_history_routes_render_without_errors(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("history")
    errors = []
    page = _page(browser, errors)
    for route in HI_ROUTES:
        page.goto(f"{server}/index.html#{route}")
        page.wait_for_selector("#main .view")
        page.wait_for_timeout(250)
        assert "გვერდის ჩატვირთვა ვერ მოხერხდა" not in page.inner_text("#main"), route
    page.goto(f"{server}/index.html#/hi/program#wwii")
    page.wait_for_selector(".hi-program")
    assert page.locator(".hi-program > li").count() == 11
    assert "ისტორია" in page.inner_text(".subject-switch")
    page.keyboard.press("Alt+E")
    page.wait_for_selector(".ka-part")
    assert page.locator(".ka-part").count() == 4
    page.fill(".search input", "ბიზანტია")
    page.wait_for_selector(".sr-item")
    assert "search.kind" not in page.inner_text(".search-results")
    assert errors == []


def test_history_practice_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("history")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/hi/cards/c11-15")
    page.wait_for_selector(".hi-dates")
    assert page.locator(".hi-dates tr").count() == len(app.history.cards["c11-15"]["dates"])
    page.click("button:has-text('ქრონოლოგია და პირები')")
    page.wait_for_selector(".exam-choice")
    assert "/hi/chronology/session/" in page.url
    for _ in range(3):
        sid = int(page.url.rsplit("/", 1)[1])
        ex_id = api.en_practice_state(sid)["data"]["exercise"]["id"]
        page.click(f".exam-choice:has-text({app.hi_chrono.bank[ex_id].answer!r})")
        page.wait_for_selector(".result.is-right")
        assert page.inner_text(".result .verdict-sub").strip()
        page.click(".next-btn")
        page.wait_for_timeout(150)
    page.click("text=დასრულება")
    page.wait_for_selector(".summary")
    assert "3 / 3" in page.inner_text(".summary")
    page.goto(f"{server}/index.html#/hi/tests")
    page.wait_for_selector(".en-topic")
    page.click("button.seg:has-text('5')")
    page.click(".setup-start button")
    page.wait_for_selector(".exam-choice")
    assert "/hi/tests/session/" in page.url and page.locator(".exam-choice").count() == 4
    page.keyboard.press("1")
    page.wait_for_selector(".result")
    page.click("a.btn:has-text('ბარათი')")
    page.wait_for_selector(".hi-dates")
    assert errors == []


def test_history_map_task_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("history")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/hi/map")
    page.wait_for_selector(".hi-maps .pick")
    assert page.locator(".hi-maps .pick").count() == len(app.history.maps)
    page.click(".hi-maps .pick >> nth=0")
    page.wait_for_selector(".hi-map-box svg")
    mid = page.url.rsplit("/", 1)[1]
    box = page.locator(".hi-map-box svg").bounding_box()
    assert box["width"] > 300 and box["height"] > 200                       # drawn, not an empty element
    assert page.locator(".hi-map-box svg text").count() > 10
    right = [q["correct"] for q in app.history.maps[mid]["questions"]]
    for i, k in enumerate(right):
        page.click(f".en-rq >> nth={i} >> .en-opt >> nth={k}")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".en-reading-result")
    assert "6 / 6" in page.inner_text(".en-reading-result")
    assert page.locator(".en-rq.is-right").count() == 6
    page.click(".hi-map-zoom")
    assert "is-wide" in page.get_attribute(".hi-map-task", "class")
    page.keyboard.press("Alt+M")
    page.wait_for_selector(".hi-maps")
    assert errors == []



def test_history_open_tasks_and_exam_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("history")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/hi/source/act-1918")
    page.wait_for_selector(".hi-source")
    assert "მუდმივი ნეიტრალური" in page.inner_text(".hi-source")
    page.fill(".hi-answer >> nth=0", "სასახლის თეთრ დარბაზში")
    page.fill(".hi-answer >> nth=4", "დემოკრატიული რესპუბლიკა")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".hi-assess-q")
    assert page.locator(".hi-assess-q").count() == 10
    assert "2 / 14" in page.inner_text(".hi-assess-head")
    page.click(".hi-assess-q >> nth=1 >> .hi-points button[data-value='1']")
    page.click("button:has-text('შეფასების შენახვა')")
    page.wait_for_selector("button:has-text('შეფასების განახლება')")
    assert app.db.scalar("SELECT score FROM hi_tasks WHERE task = 'source'") == 3
    page.goto(f"{server}/index.html#/hi/exam")
    page.click("button:has-text('გამოცდის დაწყება')")
    page.wait_for_selector(".hi-closed .en-rq")
    assert page.locator(".hi-closed .en-rq").count() == 35
    page.click(".hi-closed .en-rq >> nth=0 >> .en-opt >> nth=1")
    page.click("button.seg[data-part='map']")
    page.wait_for_selector(".hi-map-box svg")
    page.click("button.seg[data-part='event']")
    page.fill(".hi-answer >> nth=0", "მიზეზი")
    page.click("button:has-text('დასრულება')")
    page.click("button:has-text('დასრულება')")
    page.wait_for_selector("h1:has-text('გამოცდის შედეგი')")
    page.wait_for_selector("[data-part='event'] .hi-assess-q")
    assert errors == []


PH_ROUTES = ["/ph", "/ph/program", "/ph/program#optics", "/ph/exam-format", "/ph/cards", "/ph/cards/electric", "/ph/drill",
             "/ph/matching", "/ph/matching/series-parallel", "/ph/tests", "/ph/calc", "/ph/graphs", "/ph/problems", "/ph/problems/p-cycle",
             "/ph/exam", "/ph/progress",
             "/search?q=%E1%83%9A%E1%83%98%E1%83%9C%E1%83%96%E1%83%90", "/settings"]


def test_physics_routes_render_without_errors(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("physics")
    errors = []
    page = _page(browser, errors)
    for route in PH_ROUTES:
        page.goto(f"{server}/index.html#{route}")
        page.wait_for_selector("#main .view")
        page.wait_for_timeout(250)
        assert "გვერდის ჩატვირთვა ვერ მოხერხდა" not in page.inner_text("#main"), route
    page.goto(f"{server}/index.html#/ph/program")
    page.wait_for_selector(".ph-program")
    assert page.locator(".ph-program > li").count() == 10
    assert "ფიზიკა" in page.inner_text(".subject-switch")
    page.keyboard.press("Alt+E")
    page.wait_for_selector(".ka-part")
    assert page.locator(".ka-part").count() == 3
    page.goto(f"{server}/index.html#/ph/cards/electric")
    page.wait_for_selector(".ph-formulas .katex")
    assert page.locator(".ph-formulas tr").count() >= 16 and page.locator("#quantities .katex").count() >= 8
    page.click("button:has-text('ფორმულები')")
    page.wait_for_selector(".exam-choice")
    assert page.locator(".ka-question .katex").count() >= 1
    page.keyboard.press("1")
    page.wait_for_selector(".result")
    page.fill(".search input", "ლინზა")
    page.wait_for_selector(".sr-item")
    assert "search.kind" not in page.inner_text(".search-results")
    assert errors == []


GEO_ROUTES = ["/geo", "/geo/program", "/geo/program#atmosphere", "/geo/exam-format", "/geo/cards", "/geo/cards/ge-nature",
              "/geo/terms", "/geo/tests", "/geo/calc", "/geo/charts", "/geo/map", "/geo/map/world-rivers", "/geo/open", "/geo/open/energy-1", "/geo/open/region-kakheti",
              "/geo/regions", "/geo/exam", "/geo/progress",
              "/search?q=%E1%83%90%E1%83%A2%E1%83%9B%E1%83%9D%E1%83%A1%E1%83%A4%E1%83%94%E1%83%A0%E1%83%9D", "/settings"]


def test_geography_routes_render_without_errors(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("geography")
    errors = []
    page = _page(browser, errors)
    for route in GEO_ROUTES:
        page.goto(f"{server}/index.html#{route}")
        page.wait_for_selector("#main .view")
        page.wait_for_timeout(250)
        assert "გვერდის ჩატვირთვა ვერ მოხერხდა" not in page.inner_text("#main"), route
    page.goto(f"{server}/index.html#/geo/program")
    page.wait_for_selector(".geo-section")
    assert page.locator(".geo-section").count() == 4 and page.locator(".hi-program > li").count() == 20
    assert "გეოგრაფია" in page.inner_text(".subject-switch")
    page.keyboard.press("Alt+E")
    page.wait_for_selector(".ka-part")
    assert page.locator(".ka-part").count() == 2
    page.fill(".search input", "ურბანიზაცია")
    page.wait_for_selector(".sr-item")
    assert "search.kind" not in page.inner_text(".search-results")
    assert errors == []


def test_geography_practice_and_maps_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("geography")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/geo/cards")
    page.wait_for_selector(".hi-cards .pick")
    assert page.locator(".geo-section").count() == 4 and page.locator(".hi-cards .pick").count() == 20
    page.goto(f"{server}/index.html#/geo/charts")
    page.wait_for_selector(".en-topics .pick")
    page.click(".en-topics .pick >> nth=0")                                  # climate diagrams
    page.wait_for_selector(".geo-figure svg")
    box = page.locator(".geo-figure svg").bounding_box()
    assert box["width"] > 300 and box["height"] > 150
    sid = int(page.url.rsplit("/", 1)[1])
    st = api.en_practice_state(sid)["data"]
    page.keyboard.press(str(st["exercise"]["options"].index(app.geo_charts.bank[st["exercise"]["id"]].answer) + 1))
    page.wait_for_selector(".result.is-right")
    page.goto(f"{server}/index.html#/geo/calc")
    page.wait_for_selector(".en-topics .pick")
    page.click("button:has-text('დაწყება')")
    page.wait_for_selector(".exam-choice")
    assert page.locator(".geo-figure").count() == 0
    page.keyboard.press("Alt+M")
    page.wait_for_selector(".hi-maps .pick")
    assert page.locator(".hi-maps .pick").count() == len(app.geography.maps)
    page.goto(f"{server}/index.html#/geo/map/ge-regions")
    page.wait_for_selector(".hi-map-box svg")
    assert page.locator(".hi-map-box svg").bounding_box()["width"] > 300
    for i, k in enumerate(q["correct"] for q in app.geography.maps["ge-regions"]["questions"]):
        page.click(f".en-rq >> nth={i} >> .en-opt >> nth={k}")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".en-reading-result")
    assert "6 / 6" in page.inner_text(".en-reading-result")
    page.fill(".search input", "მუსონი")
    page.wait_for_selector(".sr-item")
    assert "search.kind" not in page.inner_text(".search-results")
    assert errors == []


def test_geography_open_task_and_exam_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("geography")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/geo/open")
    page.wait_for_selector(".geo-section[data-type='37'] .pick")
    assert page.locator(".geo-section").count() == 10
    page.goto(f"{server}/index.html#/geo/open/region-imereti")
    page.wait_for_selector(".geo-open-material svg")
    assert page.locator(".geo-open-table").count() == 1
    for i, text in enumerate(["იმერეთი, ცენტრი ქუთაისი", "533 906 ÷ 6 475 ≈ 82,5", "რიონი და ყვირილა", "მანგანუმი და მევენახეობა",
                              "მანგანუმის საბადოები"]):
        page.fill(f".hi-answer >> nth={i}", text)
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".hi-assess-q")
    assert "6 / 6" in page.inner_text(".hi-assess-head") and page.locator(".geo-region").count() == 1
    page.click("button:has-text('შეფასების შენახვა')")
    page.wait_for_selector("button:has-text('შეფასების განახლება')")
    page.keyboard.press("Alt+X")
    page.wait_for_selector("button:has-text('გამოცდის დაწყება')")
    page.click("button:has-text('გამოცდის დაწყება')")
    page.wait_for_selector(".hi-closed .en-rq")
    assert page.locator(".hi-closed .en-rq").count() == 27 and page.locator(".hi-closed .geo-figure").count() == 3
    page.click(".hi-closed .en-rq >> nth=0 >> .en-opt >> nth=0")
    page.click(".geo-exam-tabs .seg[data-part='36']")
    page.wait_for_selector(".geo-open-figs[data-n='4']")
    page.fill(".hi-answer >> nth=0", "ჰიდროსადგურები")
    page.click("button:has-text('დასრულება')")
    page.click("button:has-text('დასრულება')")
    page.wait_for_selector(".summary-stats")
    page.wait_for_selector("section[data-part='36'] .hi-assess-q")
    page.keyboard.press("Alt+P")
    page.wait_for_selector(".hi-exam-chart")
    assert errors == []


def test_physics_matching_and_tests_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("physics")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ph/matching/wire-length")
    page.wait_for_selector(".ph-match-grid")
    assert page.locator(".ph-cell").count() == 36
    for c, letters in enumerate(app.physics.matching["wire-length"]["answer"]):
        for L in letters:
            page.click(f".ph-cell[data-col='{c}'][data-letter='{L}']")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".en-reading-result")
    assert "5 / 5" in page.inner_text(".en-reading-result") and page.locator(".ph-match-explain li").count() == 6
    page.keyboard.press("Alt+C")
    page.wait_for_selector(".en-topics .pick")
    page.click("button:has-text('დაწყება')")
    page.wait_for_selector(".exam-choice")
    assert page.locator(".exam-choice").count() == 5
    page.keyboard.press("5")
    page.wait_for_selector(".result .katex")
    page.keyboard.press("Alt+T")
    page.wait_for_selector(".en-topics .pick")
    assert errors == []


def test_physics_graphs_problems_and_exam_in_the_browser(server, browser, app, api):
    api.create_profile("ნიკუშა", 10)
    api.select_subject("physics")
    errors = []
    page = _page(browser, errors)
    page.goto(f"{server}/index.html#/ph/graphs")
    page.wait_for_selector(".en-topics .pick")
    page.click("button:has-text('დაწყება')")
    page.wait_for_selector(".geo-figure svg")
    box = page.locator(".geo-figure svg").bounding_box()
    assert box["width"] > 300 and box["height"] > 120
    sid = int(page.url.rsplit("/", 1)[1])
    st = api.en_practice_state(sid)["data"]
    page.keyboard.press(str(st["exercise"]["options"].index(app.ph_graphs.bank[st["exercise"]["id"]].answer) + 1))
    page.wait_for_selector(".result.is-right")
    page.keyboard.press("Alt+O")                                               # problems 38–41
    page.wait_for_selector(".en-topics .pick")
    page.goto(f"{server}/index.html#/ph/problems/p-cycle")
    page.wait_for_selector(".ph-problem-text .katex")
    assert page.locator(".ph-problem-text svg").count() == 1 and page.locator(".ph-solution").count() == 5
    page.fill(".ph-solution >> nth=0", "p0/T0 = 3p0/T2, T2 = 3T0")
    page.click("button:has-text('შემოწმება')")
    page.wait_for_selector(".hi-assess-q")
    assert page.locator(".hi-assess-q").count() == 5 and page.locator(".hi-model .katex").count() >= 5
    assert "1 / 5" in page.inner_text(".hi-assess-head")
    page.click("button:has-text('შეფასების შენახვა')")
    page.wait_for_selector("button:has-text('შეფასების განახლება')")
    page.keyboard.press("Alt+X")                                               # the exam
    page.wait_for_selector("button:has-text('გამოცდის დაწყება')")
    page.click("button:has-text('გამოცდის დაწყება')")
    page.wait_for_selector(".hi-closed .en-rq")
    assert page.locator(".hi-closed .en-rq").count() == 35 and page.locator(".hi-closed .geo-figure svg").count() == 9
    assert page.locator(".ka-exam-tabs .seg").count() == 7
    page.click(".hi-closed .en-opt >> nth=0")
    page.click(".ka-exam-tabs .seg[data-part='36']")
    page.wait_for_selector(".ph-match-grid")
    page.click(".ph-cell[data-col='0'][data-letter='ა']")
    page.click(".ka-exam-tabs .seg[data-part='39']")
    page.wait_for_selector(".ph-solution")
    page.fill(".ph-solution >> nth=0", "ამოხსნა")
    page.click("button:has-text('დასრულება')")
    page.click("button:has-text('დასრულება')")
    page.wait_for_selector("h1:has-text('გამოცდის შედეგი')")
    page.wait_for_selector("[data-part='39'] .hi-assess-q")
    assert page.locator("[data-part='36'] .ph-match-explain li").count() == 6
    page.keyboard.press("Alt+P")
    page.wait_for_selector(".ph-progress")
    assert page.locator(".ph-progress tbody tr").count() == 10 and page.locator(".hi-exam-col").count() == 1
    assert errors == []

