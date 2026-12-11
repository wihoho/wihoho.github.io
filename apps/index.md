---
layout: page
title: Free Android apps
permalink: /apps/
description: "Free Android apps by tedmosby with no ads and no in-app purchases: MP3 cutter, floor plans, tournament brackets, watermarks, passport photos, video tools and more."
---

These are the Android apps currently on Google Play under [tedmosby](https://play.google.com/store/apps/developer?id=tedmosby). Most of them have no account and no internet permission, so files stay on the phone until you choose to share them. Each app links to a practical guide and to its Play listing.

{% for app in site.data.apps %}
## [{{ app.short_name }}]({{ app.path }})

{{ app.short }}

[{{ app.name }}]({{ app.path }}){% if app.post %} · [Guide]({{ app.post }}){% endif %} · [Privacy policy]({{ app.privacy }})

{% include play-cta.html id=app.id content="apps-index" %}
{% endfor %}

Older projects, including the Chrome extensions, are on the [portfolio](/portfolio/).
