# DVLP – מדריך מילוי Google Play Console

הכול כאן כבר מוכן בריפו. עוברים על הסעיפים לפי הסדר ומעתיקים. כתובת איש הקשר לכל השדות: **eladkaufman105@gmail.com**.

## איפה כל דבר בריפו

| מה | איפה |
|---|---|
| קובץ ההעלאה (AAB) | `DVLP.aab` ב-GitHub: Releases (אחרי שחרור) או Actions > Build DVLP APK > Artifacts > `DVLP-apk-aab` |
| שם האפליקציה (עברית / אנגלית) | `store/metadata/android/he-IL/title.txt`, `store/metadata/android/en-US/title.txt` |
| תיאור קצר (80 תווים) | `short_description.txt` באותן תיקיות |
| תיאור מלא (4000 תווים) | `full_description.txt` באותן תיקיות |
| מה חדש בגרסה | `changelogs/default.txt` באותן תיקיות |
| אייקון 512×512 | `store/graphics/icon-512.png` |
| גרפיקה ראשית 1024×500 | `store/graphics/feature-graphic-1024x500.png` |
| צילומי מסך, עברית he-IL (8, 1080×1920) | `store/graphics/he/01-darkroom.jpg` עד `08-private.jpg` |
| צילומי מסך, אנגלית en-US (8, 1080×1920) | `store/graphics/en/01-darkroom.jpg` עד `08-private.jpg` (הממשק באפליקציה נשאר בעברית) |
| מדיניות פרטיות | https://eladkaufman105.github.io/DVLP/privacy.html (מקור: `web/privacy.html`) |

## 1. יצירת האפליקציה
1. Play Console > **Create app**.
2. שם: `DVLP – מעבדת פילם`. שפת ברירת מחדל: עברית (he-IL). **App** (לא משחק). **Free** (חינם). מסמנים את ההצהרות (Developer Program Policies, US export laws).
3. אחרי היצירה, ב-**Dashboard** יש רשימת משימות. ממלאים אותן לפי הסעיפים כאן.

## 2. פרטי האפליקציה (Store settings / Main store listing)
- **Category**: Photography (צילום). Tags: Photo editor.
- **Contact details**: Email `eladkaufman105@gmail.com`. Website (לא חובה): https://github.com/EladKaufman105/DVLP . טלפון לא חובה.
- **Main store listing** (עברית): שם, תיאור קצר ותיאור מלא מהקבצים שבטבלה. מוסיפים תרגום באנגלית (en-US) מהקבצים המקבילים (לא חובה).
- **Graphics**: אייקון, גרפיקה ראשית, 8 תמונות לטלפון (מעלים לפי הסדר 1 עד 8: מהתיקייה `he/` לרישום he-IL, מהתיקייה `en/` לתרגום en-US). טאבלט: לא חובה.
- בטקסטים של החנות אין שמות מותגי פילם, לכן אין בעיית סימן מסחר בכרטיס. הצילומים מציגים באופן קטן שמות של סוגי פילם כפי שהם מופיעים באפליקציה, לצד ההצהרה שבתיאור שאין קשר ליצרנים. אם Google תבקש, אפשר להחליף את התמונות: `python3 tools/make_store_art.py --photos <תיקיית תמונות>` (אחרי `tools/build.sh pwa`).

## 3. הצהרות (App content)
| סעיף | מה לסמן |
|---|---|
| **Privacy policy** | `https://eladkaufman105.github.io/DVLP/privacy.html` |
| **Ads** | **No**, האפליקציה אינה מכילה פרסומות |
| **App access** | כל הפונקציות זמינות בלי התחברות (**All functionality is available without special access**) |
| **Content ratings** | ראו סעיף 4 |
| **Target audience** | **13 ומעלה** (13–15, 16–17, 18+). לא מסמנים גילאי 12 ומטה. האפליקציה אינה פונה לילדים, ולכן אין צורך בתוכנית Families |
| **News app** | No |
| **Government app** | No |
| **Financial features** | None (אין תשלומים, הלוואות, קריפטו וכו') |
| **Health** | None / אין תכונות בריאות. לא COVID-19 |
| **Advertising ID** | **No**, האפליקציה לא משתמשת במזהה פרסום (אין הרשאת AD_ID) |
| **Data safety** | ראו סעיף 5 |
| **Photo and video permissions** | לא רלוונטי: האפליקציה לא מבקשת READ_MEDIA_*; התמונות נבחרות דרך בורר הקבצים של המערכת |
| **Government/other declarations** (Health apps, Foreground services וכו') | לא רלוונטי / None |

## 4. Content rating (IARC)
1. Start questionnaire. כתובת איש קשר: `eladkaufman105@gmail.com`. קטגוריה: **Utility, Productivity, Communication, or Other** (עורך תמונות).
2. כל השאלות על אלימות, דם, מיניות, עירום, שפה גסה, סמים, אלכוהול, טבק, הימורים, פחד: **No**.
3. "האם משתמשים יכולים לתקשר או להחליף תוכן עם משתמשים אחרים בתוך האפליקציה?": **No** (שיתוף דרך חלון השיתוף של המערכת אינו תקשורת בתוך האפליקציה; אין תוכן גולשים).
4. "האם האפליקציה משתפת מיקום?": **No**. "רכישות דיגיטליות?": **No**. "גישה בלתי מוגבלת לאינטרנט / דפדפן?": **No**.
5. התוצאה הצפויה: דירוג נמוך (3+/Everyone). שומרים ומחילים.

## 5. Data safety (בטיחות נתונים), לפי השאלות בטופס
1. **Does your app collect or share any of the required user data types?** → **No**.
   - כל עיבוד התמונות וההגדרות מתבצע על המכשיר בלבד ולא עוזב אותו, ולכן לפי ההגדרה של Google זה אינו "איסוף" ואינו "שיתוף".
2. מכיוון שנבחר No, שאלות ההצפנה בזמן מעבר ("Is all of the user data collected encrypted in transit?") ושאלת בקשת מחיקת נתונים **אינן מוצגות**. אם הטופס מציג אותן בכל זאת: אין נתונים שעוברים ברשת (לאפליקציה אין הרשאת אינטרנט), ונתוני המכשיר נמחקים בהסרת האפליקציה.
3. בסוף הטופס: מאשרים שהמידע מדויק ושולחים. (מקור האמת: `web/privacy.html`.)

## 6. הגדרת שחרור וחתימה
1. **Release > Setup > App signing**: בהעלאה הראשונה בוחרים **Use Play App Signing** (ברירת מחדל). המפתח הקיים של DVLP (`keystore/dvlp-release.jks.enc`) משמש כ-**מפתח העלאה (upload key)**. Google יחתום מחדש בפני המשתמשים במפתח משלה.
2. חשוב: מי שהתקין את ה-APK מ-GitHub חתום במפתח העלאה, וגרסת Play חתומה במפתח של Google, ולכן אי אפשר לעדכן מעל. מי שעובר יצטרך להסיר ולהתקין מחדש (כדאי לשמור קודם גיבוי מתוך האפליקציה: "גיבוי ושחזור").
3. ה-AAB מכוון ל-Android 16 (API 36), כנדרש מ-31 באוגוסט 2026. `versionCode` הוא מספר ה-commits ולכן עולה בכל גרסה (נדרש על ידי Play).

## 7. בדיקה סגורה (Closed testing) לחשבון אישי חדש
חשבון מפתח אישי חדש חייב לפני פרסום ב-Production: **לפחות 12 בודקים שמצטרפים ונשארים רשומים 14 ימים רצופים**.
1. **Testing > Closed testing > Create track** (שם: `closed`).
2. **Testers**: יוצרים רשימת אימיילים (או קבוצת Google) עם 12 בודקים לפחות (עדיף 15–20 למקרה שמישהו יוצא). מעתיקים את קישור ההצטרפות (opt-in) ושולחים אותו לבודקים. כל בודק צריך ללחוץ על הקישור ולהתקין מ-Play.
3. **Create new release**: מעלים `DVLP.aab`, בשדה Release notes מדביקים את `changelogs/default.txt`. Save > Review > **Start rollout to Closed testing**. ממתינים לאישור הגרסה.
4. מחכים 14 ימים רצופים עם 12 בודקים לפחות. מומלץ שהבודקים יפתחו את האפליקציה מדי פעם ויתנו משוב.
5. אחרי 14 ימים: **Dashboard > Apply for production** ועונים על השאלות (איך גייסתם בודקים, משוב וכו'). אחרי אישור, יוצרים Production release עם אותו AAB (או חדש).

## 8. רשימת בדיקה אחרונה לפני שליחה לבדיקה
- [ ] כל סעיפי App content מסומנים כ-Complete.
- [ ] כתובת המדיניות נפתחת (בדפדפן) ומציגה עברית ואנגלית.
- [ ] ה-AAB הועלה, גרסה 1.4.0, ללא אזהרות על הרשאות (יש רק VIBRATE, ו-WRITE_EXTERNAL_STORAGE עד API 28).
- [ ] נבדק ב-Pre-launch report (אחרי העלאה) שאין קריסות.
