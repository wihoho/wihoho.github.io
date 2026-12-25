---
layout: post
title: "How to convert GPS coordinates between formats on Android"
description: "Convert lat long, DMS, UTM, MGRS, Plus Code, Maidenhead and Geohash on an Android phone, offline, and save and export the points."
image: https://play-lh.googleusercontent.com/1qqhtWhTtQHZAeJuWpKOf4BKzj1BQfdt7I_YdnOd4VSUAf5jJJSbzDpI6F5tYqyFWXSO6glA6ZI2CVCMlsOf
date: 2026-12-25 22:34:00 +0000
author: wihoho
app_id: plaincoords
generated: true
---
{% raw %}
A coordinate from a paper map, a radio call, or a text message is rarely in the format the next tool wants. [PlainCoords](/apps/plaincoords/) takes a position in one format and shows it in all the others at once: decimal lat long, degrees and decimal minutes, DMS, UTM, MGRS, Plus Code, Maidenhead and Geohash. It works offline.

These steps match the Play listing as of December 2026. The app is free, with no ads and no in-app purchases.

## Convert one coordinate

1. Install [PlainCoords](/apps/plaincoords/). It opens straight to the converter. There is no account and no sign-up.
2. Type or paste the position. You do not have to say which format it is. The app works it out from input like this:
   - `48.8582, 2.2945` or `-33.857 151.215`
   - `40°26′46″N 79°58′56″W`, with or without symbols, letters before or after
   - `N 1° 17.000′ E 103° 51.000′`
   - `31U 448251 5411932` (zone with band letter or N/S)
   - `31U DQ 48251 11932`, with or without spaces, at any precision
   - a Maidenhead locator like `FN31pr`, a full Plus Code, or a Geohash
   - a geo: link or a map link with a position in it
3. Watch for a second reading. Some input can be read two ways, such as a grid square that is also a geohash. The app says so and lets you switch.
4. Choose the format for the big readout. That one is shown large and clear, so you can read it out over a radio or copy it into a form.
5. Tap any line in the list under it to copy that format.
6. To send everything, share every format at once as text. Or open the spot in your map app.

DMS to decimal, decimal to DMS, lat long to UTM, and UTM to MGRS all happen on the same screen.

## Convert where you are standing

The Here tab shows your own GPS position in every format, with its accuracy and GPS altitude. It follows you as you move. Location is asked for only when you tap "Use my location", and only while the app is open. This is handy when someone asks for your MGRS grid or your QTH locator and you do not want to work it out.

## Keep a list of points

1. Save any coordinate, or your current position, with a name.
2. Add a place by typing it in any format, for example an MGRS grid read off a paper map or a QTH locator from a log.
3. Pick two saved places to see the distance and bearing between them. The listing says this uses the WGS84 ellipsoid and is accurate to the metre. You also see the distance and bearing to every other place.
4. Set units to metres, feet or nautical miles.
5. Rename places as needed. A delete can be undone.

To move the list somewhere else, export all places as CSV (every format in its own column), GPX waypoints for GPS units and hiking apps, or KML for globe and map apps.

The app has no internet permission. Conversions happen on the phone, and your places stay there unless you share or export them. There are no analytics and no tracking. Light and dark themes and large text are supported.

## What it cannot do

All positions use WGS84. There is no setting for another datum.

UTM and MGRS only cover 80°S to 84°N. Closer to the poles, use lat long instead.

Plus Codes must be full codes. A short code paired with a town name is not on the list of supported input.

The listing describes PlainCoords as a tool for everyday and outdoor use. For anything critical, check the position against an official source.
{% endraw %}

{% include play-cta.html id="plaincoords" content="guide" %}
