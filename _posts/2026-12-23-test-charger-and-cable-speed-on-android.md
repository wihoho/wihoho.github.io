---
layout: post
title: "How to Test Charger and Cable Speed on Android"
description: "Measure charging current in mA and estimated watts on Android, then compare chargers, cables and power banks to find the slow one."
image: https://play-lh.googleusercontent.com/pcsb/AEecpha2UoIGWa3c4SuPmDpgRVzn1tr_h15IvAbsXESvM239s56yS-bwtXfl5qvw1N6FAP8pXt6ousuMmKLGEeQLOp9POuPuLDA
date: 2026-12-23 22:33:36 +0000
author: wihoho
app_id: plainamp
generated: true
---
{% raw %}
A slow charge usually comes down to the charger, the cable, or a power bank that is weaker than its label. [PlainAmp](/apps/plainamp/) shows the current flowing into your phone's battery in mA, the battery voltage, and an estimate of the watts. Swap one part at a time and you can see which one is holding you back.

These steps match the Play listing as of December 2026. The app is free, with no ads, no account, and no in-app purchases.

## Check the speed of one charger

1. Install [PlainAmp](/apps/plainamp/) and open it.
2. Plug in. The ampere meter view shows live current in mA, plus voltage and temperature. Current can flow into the battery or out of it, so you can tell whether the phone is actually gaining charge.
3. Read the watts. They are measured current × voltage at the battery, and the app always marks them as an estimate.
4. If a number looks odd, open the Raw readings sheet. Phone makers report current differently, in µA or mA, with a plus or minus sign. PlainAmp learns your phone's way automatically, and the sheet shows exactly what your phone reports.
5. Give it a few minutes. The time to 80% and to full is worked out from your last few minutes of charging, so it settles once there is some data.

If your phone does not report current at all, PlainAmp says so instead of inventing a number.

## Compare chargers, cables and power banks

1. Name each charger or cable once, for example "Desk 45W" or "Car USB". PlainAmp remembers it.
2. Charge with it. Every charge is logged with start and end %, duration, average and peak, mAh added, and the hottest temperature.
3. Repeat with the next charger, cable or power bank.
4. Open the side-by-side comparison. It lists average and peak watts and minutes per 10%, with the fastest first.

For a fair test, change only one thing at a time. Keep the same cable while you try different chargers, then the same charger while you try different cables. It also helps to start each test at a similar battery %.

Each charge also has its own charging curve. It plots watts, current or temperature against battery %, so you can see where a charge slowed down. To keep your own records, export the history as CSV and open it in a spreadsheet.

## Stop at 80% and keep an eye on heat

You can set a charge alarm and get a notification at 80%, 90% or any level you pick. There is also an optional warning when the battery gets hot while charging.

To keep the alarm and the log working with the app closed, turn on "Watch in background". It shows a small notification, so you can see that it is on.

For charging overnight, the charging screen is a dark bedside display with a big battery %, the current and the time to full. It keeps the screen on while it is open, closes by itself when you unplug, and never shows over your lock screen.

Over several charges, PlainAmp also estimates your battery's full capacity in mAh. Enter the design capacity and it shows health as a percentage of that. On Android 14 and newer the cycle count comes from the phone. On older versions PlainAmp counts cycles itself.

## What PlainAmp cannot do

It measures charging speed. It does not make your phone charge faster. A weak charger stays weak; the app only shows you which one it is.

The readings come from your phone's own battery sensor and vary by device. Some phones with two battery cells report only one cell, so the real total can be about double what you see. The watts are battery-side power, so the charger itself delivers a little more than the number shown. Your readings and history stay on your phone.
{% endraw %}

{% include play-cta.html id="plainamp" content="guide" %}
