# DVLP 0.1.13 – רשימת מילוי ל-Google Play Console

מדריך צעד אחר צעד, אפשר לעבוד איתו מהטלפון או מהמחשב (בטלפון עדיף לפתוח את Play Console בדפדפן במצב "אתר למחשב"). עוברים על הסעיפים לפי הסדר. ליד כל שדה כתוב מה למלא, ובדרך כלל אפשר פשוט להעתיק.

**ייתכן שהניסוח במסכים של Google שונה במעט** ממה שכתוב כאן, כי הממשק מתעדכן. המשמעות של כל שאלה נשארת אותה משמעות. אם משהו לא נראה כמו שכתוב, חפשו את השדה הדומה ביותר, ובסעיף "מה לא אומת" בסוף יש רשימה של הדברים שלא הצלחנו לוודא.

**כתובת האימייל לכל השדות: `eladkaufman105@gmail.com`**

## 0. מה יש בחבילה

| מה | איפה (בתיקיית החבילה, או בריפו תחת `store/`) |
|---|---|
| אייקון 512×512 | `icon-512.png` |
| גרפיקה ראשית 1024×500 | עברית: `feature-graphic-1024x500.png` · אנגלית (en-US): `feature-graphic-1024x500-en.png` |
| תמונות לטלפון, עברית (8, לפי הסדר 01 עד 08) | `he/` |
| תמונות לטלפון, אנגלית (8, לפי הסדר 01 עד 08) | `en/` (הממשק בתוך התמונות באנגלית, כמו באפליקציה 0.1.13) |
| טקסטים: שם, תיאור קצר, תיאור מלא, מה חדש | `metadata/he-IL/` ו-`metadata/en-US/` |
| קובץ ההעלאה | `DVLP.aab` מדף ה-Release של גרסה **v0.1.13** ב-GitHub (ראו סעיף 7) |

הטקסטים הקצרים, להעתקה ישירה:

- **שם (עברית):** `DVLP – מעבדת פילם`
- **שם (אנגלית):** `DVLP – Film Lab`
- **תיאור קצר (עברית):** `לוקים בסגנון פילם ופיתוח RAW. הכול על המכשיר, בלי חשבון ובלי פרסומות`
- **תיאור קצר (אנגלית):** `Film-inspired looks and RAW development. All on your device, no account, no ads`
- **מה חדש (עברית):** `גרסה 0.1.13: חותמת התאריך מציגה עכשיו תמיד את הרגע האמיתי שבו התמונה צולמה (נקרא מהתמונה עצמה) ואי אפשר יותר לערוך אותה; בתמונה בלי תאריך צילום החותמת פשוט כבויה. עוצמת הפילם מתחילה עכשיו על 85% בתמונות רגילות ועל 100% בקבצי RAW, ו"איפוס" מחזיר לערך הנכון. "עיבוד עמוק" נשאר דלוק כברירת מחדל.`
- **מה חדש (אנגלית):** `Version 0.1.13: The date stamp now always shows the real moment the photo was taken (read from the photo itself) and can no longer be edited; photos without a capture date simply have the stamp switched off. Film strength now starts at 85% for regular photos and 100% for RAW files, and Reset returns to the right value. "Deep process" stays on by default.`
- את **התיאור המלא** מעתיקים כולו מהקובץ `full_description.txt` (אותה תיקייה). אסור לשנות בו שמות של מותגי פילם.

## 1. יצירת האפליקציה

1. נכנסים ל-https://play.google.com/console ומתחברים עם חשבון המפתח.
2. **Create app** (יצירת אפליקציה).
3. **App name**: `DVLP – מעבדת פילם`.
4. **Default language**: עברית – `he-IL`.
5. **App or game**: **App** (אפליקציה).
6. **Free or paid**: **Free** (חינם).
7. **Declarations**: מסמנים את שתי ההצהרות (עמידה ב-Developer Program Policies ובחוקי הייצוא של ארה"ב).
8. **Create app**. מגיעים ללוח הבקרה (Dashboard) עם רשימת משימות. ממלאים אותן לפי הסעיפים הבאים.

## 2. הצהרות על האפליקציה (App content)

הנתיב: **Policy and programs > App content** (בתפריט הצד, אחרי היצירה). לכל שורה לוחצים **Start** או **Manage**.

| סעיף | מה למלא |
|---|---|
| **Privacy policy** | `https://eladkaufman.com/DVLP/privacy.html` |
| **Ads** | **No, my app does not contain ads** |
| **App access** | **All functionality is available without special access** (אין התחברות ואין חשבון) |
| **Content rating** | סעיף 3 |
| **Target audience and content** | סעיף 4 |
| **Data safety** | סעיף 5 |
| **Government apps** | **No** (לא אפליקציית ממשלה) |
| **Financial features** | **My app doesn't provide any financial features** (אין תשלומים, הלוואות, קריפטו) |
| **Health** | **My app doesn't have any health features** (בכל השאלות על בריאות ו-COVID: לא) |
| **News apps** | **No** (לא אפליקציית חדשות) |
| **Advertising ID** | **No**, האפליקציה לא משתמשת במזהה פרסום |
| **Photo and video permissions** | לא רלוונטי. האפליקציה לא מבקשת גישה לגלריה, התמונות נבחרות דרך בורר הקבצים של המערכת. אם המסך מוצג בכל זאת: לבחור שהאפליקציה לא משתמשת בהרשאות האלה |
| שאר ההצהרות (Foreground services, VPN, SMS ועוד) | לא רלוונטי / **No** |

## 3. דירוג תוכן (Content rating, IARC)

הנתיב: **App content > Content rating > Start questionnaire**.

1. אימייל: `eladkaufman105@gmail.com`.
2. קטגוריה: **Utility, Productivity, Communication or Other** (שירות/פרודוקטיביות/אחר). זה עורך תמונות, לא משחק ולא רשת חברתית. ייתכן שהניסוח של הקטגוריה שונה.
3. התשובות לשאלות:
   - אלימות, דם, אכזריות: **No**
   - תוכן מיני או עירום: **No**
   - שפה גסה: **No**
   - סמים, אלכוהול, טבק: **No**
   - הימורים (אמיתיים או מדומים): **No**
   - תוכן מפחיד: **No**
   - האם משתמשים יכולים לתקשר זה עם זה או לשתף תוכן בתוך האפליקציה (תוכן גולשים)? **No**. אין באפליקציה צ'אט, פרופילים או פיד. שיתוף תמונה או קוד לוק נעשה דרך חלון השיתוף של אנדרואיד לאפליקציות אחרות
   - שיתוף מיקום: **No**
   - רכישות דיגיטליות: **No**
   - גישה חופשית לאינטרנט או דפדפן: **No** (אין הרשאת אינטרנט)
4. **Save**, בודקים את הסיכום (Summary) ולוחצים **Submit**. הדירוג הצפוי נמוך (לכל הגילאים / 3+).

## 4. קהל יעד (Target audience and content)

1. **Target age groups**: מסמנים **13–15**, **16–17**, **18 ומעלה**. **לא** מסמנים גילאי 12 ומטה.
   - ההחלטה: 13+ ולא פחות, כדי לא להיכנס למגבלות של אפליקציות לילדים ולשמור פתוחה האפשרות להוסיף פרסומות בעתיד.
2. **Store presence**: האפליקציה לא מושכת ילדים בטעות (אין דמויות, צבעים או משחקים לילדים). עונים **No** ל"האם האפליקציה מושכת ילדים".
3. אם נשאלים על תוכנית Families: לא רלוונטי.

## 5. בטיחות נתונים (Data safety)

הנתיב: **App content > Data safety > Start**.

1. **Does your app collect or share any of the required user data types?** → **No**.
   - הסיבה: כל עיבוד התמונות וההגדרות נעשה במכשיר ולא יוצא ממנו, ולכן אין "איסוף" ואין "שיתוף" במובן של Google. לאפליקציה אין הרשאת אינטרנט ואין שרת.
2. אם נשאלים: **Is all of the user data collected encrypted in transit?** ו-**Do you provide a way for users to request that their data is deleted?** – כשבוחרים No באיסוף השאלות האלה בדרך כלל לא מוצגות. אם הן מוצגות: אין נתונים שעוברים ברשת, והנתונים במכשיר נמחקים כשמסירים את האפליקציה.
3. מזינים את כתובת מדיניות הפרטיות (אותה כתובת מסעיף 2) אם מבקשים.
4. **Save > Submit**. בסוף Google מציגה בכרטיס האפליקציה: "No data collected / No data shared".

## 6. כרטיס האפליקציה (Main store listing)

הנתיב: **Grow users > Store presence > Main store listing** (או **Store settings** לקטגוריה ולפרטי קשר).

**הגדרות (Store settings):**
- **App category**: **Photography** (צילום). **Tags** (אם מבקשים): Photo editor.
- **Contact details**: Email `eladkaufman105@gmail.com`. אתר (לא חובה): `https://github.com/EladKaufman105/DVLP`. טלפון: לא חובה.

**כרטיס בעברית (he-IL, שפת ברירת המחדל):**
- שם, תיאור קצר, תיאור מלא: מהסעיף 0.
- **App icon**: `icon-512.png`
- **Feature graphic**: `feature-graphic-1024x500-en.png` (באנגלית; לעברית יש את `feature-graphic-1024x500.png`)
- **Phone screenshots**: מעלים את שמונת הקבצים מהתיקייה `he/` **לפי הסדר**: `01-darkroom`, `02-looks`, `03-raw`, `04-effects`, `05-strips`, `06-share`, `07-roll`, `08-private`.
- **Tablet / Chromebook / Wear / TV**: לא חובה, מדלגים.

**תרגום לאנגלית (en-US) – לא חובה אבל מומלץ:**
1. באותו מסך: **Manage translations** (או **Add language**) > **English (United States) – en-US**.
2. מדביקים את השם, התיאור הקצר והתיאור המלא באנגלית.
3. **Phone screenshots**: שמונת הקבצים מ-`en/` לפי אותו סדר. אייקון וגרפיקה ראשית אפשר להשתמש באותם קבצים.

**דרישות הקבצים (כבר מתקיימות בחבילה):** אייקון 512×512 PNG עד 1MB; גרפיקה ראשית 1024×500, JPEG או PNG בלי שקיפות; תמונות טלפון: 2 עד 8, כל צלע בין 320 ל-3840 פיקסלים, יחס עד 2.3:1 (אצלנו 1080×1920, יחס 9:16), JPEG או PNG בלי שקיפות, עד 8MB לתמונה.

**Save**.

## 7. הגרסה: יצירת ה-AAB והעלאה

1. **להשיג את הקובץ `DVLP.aab`**: ב-GitHub נכנסים ל-`https://github.com/EladKaufman105/DVLP/releases`, פותחים את **v0.1.13**, ובחלק **Assets** מורידים את `DVLP.aab` (לא את ה-APK).
   - אם עוד אין Release בשם v0.1.13: ב-GitHub נכנסים ל-**Actions > Build DVLP APK > Run workflow**, מסמנים `release` ומריצים. אחרי כמה דקות ה-Release מופיע עם `DVLP.aab` ו-`DVLP.apk`.
2. **חתימה (App signing):** בהעלאה הראשונה Play מציעה **Play App Signing** (ברירת מחדל) – ממשיכים איתה. המפתח של DVLP (`keystore/dvlp-release.jks.enc` שנוצר ב-GitHub) משמש כ-**upload key** (מפתח העלאה), ו-Google חותמת מחדש בפני המשתמשים.
   - חשוב: אפליקציה שהותקנה מ-APK של GitHub חתומה במפתח אחר מזה שבגרסת Play, ולכן אי אפשר לעדכן אחת מעל השנייה. מי שעובר מ-GitHub ל-Play יצטרך להסיר ולהתקין מחדש (קודם לגבות מתוך האפליקציה: "גיבוי ושחזור").
3. חשבון מפתח **אישי חדש** חייב קודם **בדיקה סגורה**, ורק אחריה אפשר ל-Production (סעיפים 8 ו-9).

## 8. בדיקה סגורה (Closed testing)

הכלל לחשבון אישי חדש (שנפתח אחרי 13.11.2023): בדיקה סגורה עם **לפחות 12 בודקים שנשארים רשומים ברצף לפחות 14 ימים**. כל עוד זה לא הושלם, Production נעול.

**א. יצירת הבדיקה**
1. **Test and release > Testing > Closed testing** (בתפריט הצד). יש מסלול ברירת מחדל בשם Closed testing; אפשר ליצור חדש עם **Create track**.
2. בלשונית **Testers**: **Create email list** (שם לרשימה, למשל `DVLP testers`), ומדביקים כתובות Gmail של הבודקים מופרדות בפסיקים (או מעלים קובץ CSV). **לחלופין**: מזינים כתובת של **Google Group** (אפשר ליצור קבוצה חינם ב-groups.google.com ולהוסיף אליה אנשים, וכך קל להוסיף בודקים אחר כך).
3. **Feedback URL or email address**: `eladkaufman105@gmail.com`.
4. **Save**.

**ב. העלאת הגרסה**
1. בלשונית **Releases**: **Create new release**.
2. **App bundles**: מעלים `DVLP.aab`.
3. **Release name**: `0.1.13`.
4. **Release notes**: מדביקים (הפורמט עם התגיות הוא של Play, ייתכן שהמסך מציע שדה נפרד לכל שפה):
```
<he-IL>
גרסה 0.1.13: חותמת התאריך מציגה עכשיו תמיד את הרגע האמיתי שבו התמונה צולמה (נקרא מהתמונה עצמה) ואי אפשר יותר לערוך אותה; בתמונה בלי תאריך צילום החותמת פשוט כבויה. עוצמת הפילם מתחילה עכשיו על 85% בתמונות רגילות ועל 100% בקבצי RAW, ו"איפוס" מחזיר לערך הנכון. "עיבוד עמוק" נשאר דלוק כברירת מחדל.
</he-IL>
<en-US>
Version 0.1.13: The date stamp now always shows the real moment the photo was taken (read from the photo itself) and can no longer be edited; photos without a capture date simply have the stamp switched off. Film strength now starts at 85% for regular photos and 100% for RAW files, and Reset returns to the right value. "Deep process" stays on by default.
</en-US>
```
5. **Next > Save > Go to publishing overview > Send changes for review**, ואז **Start rollout to Closed testing** (השמות המדויקים של הכפתורים עשויים להשתנות). ממתינים לאישור של Google (מהשעות עד כמה ימים).

**ג. הזמנת הבודקים**
1. אחרי שהגרסה אושרה, בלשונית **Testers** מעתיקים את קישור ההצטרפות (**Join on the web** / **Copy link**).
2. שולחים אותו ל-12 בודקים לפחות. **עדיף 15 עד 20**, למקרה שמישהו יעזוב. כל בודק צריך:
   - לפתוח את הקישור **עם אותו חשבון Google שהוזן ברשימה**,
   - ללחוץ **Become a tester** (להפוך לבודק),
   - להתקין את האפליקציה מ-Play (הקישור שבדף).
3. חשוב שכל בודק יישאר רשום 14 ימים ברצף, ללא יציאה. מי שיצא וחזר, הספירה שלו מתחילה מחדש. כדאי לבקש מהם לפתוח את האפליקציה מדי פעם ולשלוח משוב.
4. את מספר הבודקים הפעילים רואים בלוח הבקרה (Dashboard). ייתכן שהמונה מתעדכן באיחור.

## 9. מעבר ל-Production

1. אחרי 14 ימים עם 12 בודקים לפחות: **Dashboard > Apply for production**.
2. עונים על השאלות (על הבדיקה הסגורה, על האפליקציה ועל מוכנות לפרסום). אפשר לכתוב בקצרה: האפליקציה בדוקה על ידי 12+ בודקים, כל הפונקציות עובדות על המכשיר, אין איסוף נתונים.
3. ממתינים לאישור. לפי Google הבדיקה לוקחת בדרך כלל עד שבעה ימים, ולפעמים יותר.
4. אחרי האישור: **Test and release > Production > Create new release**, מעלים את אותו `DVLP.aab` (או חדש עם מספר גרסה גבוה יותר), מדביקים את הערות הגרסה, **Countries/regions**: בוחרים את המדינות (לפחות ישראל), ואז **Send for review** ו-**Start rollout to production**.
5. אחרי הפרסום: מומלץ לבדוק ב-**Pre-launch report** (בבדיקות הסגורות) שאין קריסות.

## 10. רשימת בדיקה לפני כל שליחה

- [ ] כל סעיפי **App content** מסומנים Complete.
- [ ] כתובת מדיניות הפרטיות נפתחת בדפדפן ומציגה עברית ואנגלית.
- [ ] ה-`DVLP.aab` הוא מגרסה v0.1.13, ובדף ההרשאות רק רטט (VIBRATE), ו-WRITE_EXTERNAL_STORAGE עד אנדרואיד 9. אין הרשאת אינטרנט.
- [ ] בטקסטים ובתמונות אין שמות של מותגי פילם. התיאור המלא כולל את ההצהרה שאין קשר ליצרני פילם או מצלמות.
- [ ] 8 תמונות לטלפון בכל שפה, בסדר הנכון.

## מה לא אומת

אלה פרטים שנכתבו מהידע על Play Console ולא נבדקו מול המסכים העדכניים, ולכן ייתכן שהניסוח או המיקום שונים:
- שמות הכפתורים והתפריטים המדויקים (Test and release, Policy and programs ועוד) ומסלול ה-Send changes for review.
- רשימת הקטגוריות ושאלות המדויקות בשאלון דירוג התוכן, והדירוג הסופי שיתקבל.
- שאלות המשך בטופס Data safety (הצפנה ומחיקה) – מוצגות רק במקרים מסוימים.
- הפורמט של הערות הגרסה עם תגיות השפה.
- סוג החשבון הנדרש לבדיקה הסגורה: הכלל חל על חשבונות **אישיים** שנפתחו אחרי 13.11.2023. אם החשבון של Elad ישן יותר או ארגוני, ייתכן שלא נדרשים 12 בודקים.
- הסעיף על Play App Signing, ועל כך שה-upload key הוא מפתח ה-keystore של הפרויקט, נלקח מהתיעוד של הפרויקט ולא נבדק מול Play.
- מכיוון שמספר הגרסה אופס ל-0.1.0, יש לוודא שה-`versionCode` ב-AAB (מספר ה-commits) גבוה מכל מה שכבר הועלה ל-Play. זה לא נבדק כאן.

## מקורות

- דרישות בדיקה לחשבונות אישיים חדשים (12 בודקים, 14 ימים ברצף, Apply for production, זמן בדיקה עד כשבעה ימים): https://support.google.com/googleplay/android-developer/answer/14151465
- דרישות תמונות: אייקון 512×512 32-bit PNG עד 1024KB, גרפיקה ראשית 1024×500, תמונות טלפון 2–8, 320–3840 פיקסלים, עד 8MB: https://support.google.com/googleplay/android-developer/answer/9866151
- טופס Data safety (חובה גם בלי איסוף נתונים; עיבוד במכשיר בלבד אינו נחשב איסוף; חובה מדיניות פרטיות): https://support.google.com/googleplay/android-developer/answer/10787469
- שאלון דירוג התוכן (App content > Content rating, אימייל ל-IARC): https://support.google.com/googleplay/android-developer/answer/9859655
- מדיניות הפרטיות של DVLP (מקור: `web/privacy.html`): https://eladkaufman.com/DVLP/privacy.html
