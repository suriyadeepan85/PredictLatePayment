# Recording guide: Late Payment Prediction (about 11 to 12 minutes)

One video: slides 1 to 15 of `late_payment_recording.pptx`, with the live app demo during slide 7. The script to read is in each slide's speaker notes. Anything in [brackets] is an instruction, not something to say. Slides 16 onward are backup slides for questions and are not presented.

## Timing
| Part | Slides | Time |
|---|---|---|
| Opening, why we built it, problem, solution, what's different | 1 to 5 | 2:40 |
| How the model works | 6 | 0:50 |
| Real example, then the live demo | 7 | 3:10 |
| Results and benefits | 8 to 9 | 1:20 |
| ROI and the pilot | 10 to 11 | 1:40 |
| Industry trends, where it fits, reuse | 12 to 14 | 1:50 |
| Close | 15 | 0:40 |
| **Total** | | **about 11 to 12 minutes** |

## 5-minute version
Use `late_payment_5min.pptx`: 7 slides, about 2.5 minutes of speaking plus about 2 minutes in the app. The demo (during slide 4) shows only invoice 8401420623: the 48% to 83% jump, the reason, and the call brief. Then type 5 and press Enter. Slides 8 to 39 are backup.

## Tonight, before recording (15 minutes)
1. **Check the AI works.** In Streamlit Cloud, Settings → Secrets must have `ANTHROPIC_API_KEY`. Open invoice 3922850581 and click **AI draft** once. If you see an AI draft, you are set. If it says **AI unavailable: template used**, the key is missing or wrong: fix it, or keep going and say "without the AI service it falls back to a template".
2. **Warm the app.** Log in, pick **10-day check: the IBM set**, click **Lock**, go to **Today's run**, click **Run today's batch**. Leave the tab open.
3. **Browser:** zoom 90%, close other tabs, turn off notifications (Windows: Focus assist or Do not disturb).
4. **PowerPoint:** open the deck, Slide Show → **Presenter View** on, so you can read the notes. If you have one screen, print the notes or open them on a phone or second device.
5. **Microphone:** use a headset. Record a 10-second test and play it back.

## How to record on a Windows laptop
Pick one. Option A is the easiest on a company laptop.

**A. Teams (recommended)**
1. Teams → Calendar → **Meet now** → Start meeting (alone).
2. **Share** → **Screen** (your whole screen, not a window).
3. More (…) → **Record and transcribe** → Start recording.
4. Present the slides and the demo. Switch between PowerPoint and the browser with **Alt+Tab**.
5. Stop recording, end the meeting. The video appears in the meeting chat and in OneDrive under Recordings; download it as MP4.

**B. Clipchamp (built into Windows 11)**
Open Clipchamp → Record & create → **Screen and camera** (or **Screen**) → choose the whole screen and your microphone → record → export as MP4 at 1080p.

**C. PowerPoint's own Record** is not suitable: it records the slides only, not the browser demo.

## The demo path (during slide 7), click by click
The words to say are in slide 7's notes, after the real-example part.

1. Alt+Tab to the browser. You are on **Today's run** (already run). Point at High, Medium and Low.
2. **Invoices**. Top row: invoice **8401420623**. Open it.
3. Point at **48%** (invoice day) and **83%** (today).
4. Scroll to **What moved the score** and the note about being billed twice.
5. Point at **Open dispute: no reminder**.
6. Zoom to about 120% (Ctrl and +). Click **Write call brief**, then open the **Call brief** section if it is collapsed. Scroll through it slowly. Zoom back (Ctrl and 0).
7. Open invoice **3922850581** (ninth in the list).
8. Click **AI draft**. Scroll through the email.
9. Click **Approve**, then **Send (simulated)**.
10. Go to **Actions**: worklist, Outbox, action log.
11. Alt+Tab to PowerPoint, type **8**, press Enter.

## Tips
- Speak a little slower than feels natural, and pause for a second after each slide change.
- In slideshow mode, type a slide number and press Enter to jump to it.
- If you stumble, keep going; trim it later, or re-record just that part and join the clips in Clipchamp.
- Watch the full video once before sending it.
