Paste the **Global block** at the start of every Stitch prompt, then add one screen block. Fill the `[ ]` placeholders from `design.md`, which I haven't seen.

**Global block**

```
Mobile app, Android, portrait 360x800. App: RoadWatch, a citizen app for reporting road damage (potholes, cracks) with one photo. Goal: fewest possible steps. Clean, calm, civic, high contrast, large touch targets (min 48dp), one primary action per screen.

Design system: primary color [hex], secondary [hex], background [hex], surface [hex], error [hex]. Heading font PlusJakartaSans (SemiBold/Bold). Body font Inter. Corner radius [x]dp. Spacing scale 8/16/24.

Header on every screen: a language toggle in the trailing corner showing the other language's name ("العربية" in English, "English" in Arabic). Use start/end alignment so the layout mirrors for RTL.

Severity is shown as a chip with text (Low, Medium, High, None), never by color alone. Any AI result shows this exact line: "Preliminary, image-based indicator. Not a professional engineering assessment."
```

**Screen 1: Privacy (first launch)**

```
Screen: Privacy notice. Header: logo and app name on the leading side, language toggle on the trailing side. Body: large illustration or icon, title "Before you start", three short lines with icons: "Your photo and location are sent to the municipal authority.", "No account needed.", "AI results are preliminary." Bottom: one full-width primary button "Continue".
```

**Screen 2: Home**

```
Screen: Home. Header: authority name "Municipal Services" on the leading side, language toggle on the trailing side. Center: headline "Report a road problem" and a short supporting line "No account needed." Below: a large primary button with a camera icon "Take photo", and a secondary outlined button with a gallery icon "Choose from gallery". Nothing else on the screen.
```

**Screen 3: Review (generate each state as its own frame)**

```
Screen: Review report. Header: back arrow (leading), title "Review report", language toggle (trailing). Content, top to bottom:
1. Large photo preview (16:10, rounded) with a small "Retake" button overlaid on it.
2. AI result card.
3. Location row, one line with a status icon.
4. Optional note field, one line "Add a note (optional)", with a "0/500" counter.
5. Sticky bottom bar: one short helper line above a full-width primary button.

State A, analyzing: AI card shows a spinner, "Analyzing your photo…" and a smaller hint "The server may be waking up." Location row: "Location ready" with small coordinates "30.04440, 31.23570". Bottom bar: helper line "Waiting for the analysis", button "Submit report" disabled.

State B, detected: AI card shows category "Pothole", confidence "82%", severity chip "High", and the preliminary line. Location ready. Button "Submit report" enabled.

State C, no detection: AI card shows "No supported road damage detected." with an outlined button "Retake". Chip "None". Button label "Submit anyway".

State D, analysis error: AI card shows the message "The server took too long to respond. Please try again." with a filled "Try again" button and an outlined "Choose another photo" button. Submit disabled.

State E, location blocked: AI card as in State B. Location row in error style: "Location is required to submit a report." with text buttons "Retry" and "Open settings". Bottom helper line "Location required". Submit disabled.

State F, submitting: button shows a spinner and is disabled. An inline error banner above the bottom bar is shown in a separate variant: "Could not submit. Check your connection and try again." with a "Try again" button.
```

**Screen 4: Confirmation**

```
Screen: Confirmation. Header: only the language toggle (trailing). Center: large success check icon, title "Report submitted", a copyable chip with the report ID "b2c1d4a0", category "Pothole", severity chip "High", and the preliminary line. Bottom: full-width primary button "Report another problem".
```

**RTL variant (run after the English frames are approved)**

```
Duplicate the same screen in Arabic, fully mirrored (RTL). Keep numbers, coordinates and the report ID left-to-right. Text: [Arabic strings].
```

