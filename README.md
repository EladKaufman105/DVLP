# DVLP – חדר חושך בכיס

אפליקציית אנדרואיד לעיבוד תמונות בסגנון פילם: 37 פילמים, פיתוח RAW, גיבוי ושחזור של האהובים והלוקים (dvlp-backup.json), יצירת סטריפים (35 מ"מ ופוטובוט). עובדת לגמרי בלי אינטרנט. זו אפליקציית ווב (WebView) עם חיבור מקומי למכשיר.

## התקנה
1. נכנסים ל-[Releases](../../releases/latest) מהטלפון ומורידים את **DVLP.apk**.
2. פותחים את הקובץ ומאשרים "התקנה ממקור זה".
3. גרסה חדשה מותקנת ישירות מעל הישנה (אותה חתימה).

## שימוש
- **פתיחת תמונה** או **יצירת סטריפ** בתוך האפליקציה: אפשר לבחור JPEG, PNG, WebP וגם RAW (DNG, CR2, CR3, NEF, ARW, RAF ועוד).
- **שיתוף מאפליקציה אחרת** (גלריה, קבצים, מצלמה): שיתוף > DVLP. תמונה אחת נפתחת לעריכה, שתיים עד שש נפתחות כסטריפ.
- **שמירה**: ההדפסה נשמרת בגלריה, בתיקייה `Pictures/DVLP`.

## איפה הקוד
- **מקור האפליקציה: `web/`** (`index.html`, `js/`, `luts/`, `raw/`). זה המקום היחיד שעורכים.
- `tools/build.sh` בונה ממנו את שלושת היעדים: `app/src/main/assets/web/` (אנדרואיד, נשמר בריפו), `dist/pwa/` (האתר ב-Pages) ו-`dist/artifact/` (גרסת claude.ai, כולל `files.json`). `dist/` לא נשמר בריפו.
- אחרי עריכה ב-`web/` מריצים `tools/build.sh` ומעלים גם את הקבצים שנוצרו תחת `app/src/main/assets/web/` (ה-CI נכשל אם הם לא מעודכנים).
- בדיקות: `pip install -r tests/requirements.txt && playwright install chromium && tools/build.sh && python -m pytest tests`.

## גרסאות ושחרור
- הגרסה נמצאת בקובץ `VERSION`. `versionCode` הוא מספר ה-commits.
- כל דחיפה ל-`main` מריצה בדיקות ומפרסמת את האתר ב-Pages (ללא קשר למפתח).
- **שחרור APK:** מעדכנים את `VERSION`, ואז `git tag vX.Y.Z && git push origin vX.Y.Z`. התג חייב להיות זהה ל-`VERSION`. ה-APK יופיע ב-Releases.
- הגרסה מוצגת בתחתית מסך הבית באפליקציה.

## מפתח החתימה
- המפתח הישן והסיסמה שלו היו גלויים בריפו ולכן הוצאו משימוש. המפתח החדש אינו שמור כקובץ רגיל.
- הוא נשמר מוצפן ב-`keystore/dvlp-release.jks.enc`, והסיסמה היא הסוד `DVLP_KEY_PASS` ב-GitHub (Settings > Secrets > Actions). הסיסמה לא בריפו.
- הקמה חד-פעמית: (1) יוצרים סוד `DVLP_KEY_PASS` (סיסמה אקראית, 16 תווים לפחות, ושומרים עותק במנהל סיסמאות) ב-https://github.com/EladKaufman105/DVLP/settings/secrets/actions/new ; (2) ב-Actions מריצים את **Rotate signing key**. הוא יוצר את המפתח, מצפין ושומר.
- בלי הסוד או בלי הקובץ, בניית ה-APK נכשלת עם הודעה ברורה. האתר (Pages) לא תלוי במפתח.
- בפעם הראשונה צריך להסיר את האפליקציה הישנה ולהתקין את החדשה (החתימה השתנתה). מפתח חדש בעתיד = התקנה מחדש.

## רישיונות
- ה-LUT של הפילמים: CC BY-SA 4.0 (פירוט ב-`LICENSE-LUTS.txt`).
- פיתוח RAW: LibRaw (LGPL-2.1 / CDDL-1.0) דרך libraw-wasm (ISC), בלי שינוי (`app/src/main/assets/web/raw/NOTICE.txt`).
- גופנים: Barlow Condensed, Cousine, IBM Plex Sans Hebrew, כולם SIL OFL 1.1.
- פירוט מלא: `LICENSES.txt`.
- הקוד שנכתב עבור DVLP (מחוץ לרכיבים שלמעלה) אינו מוגדר ברישיון: כל הזכויות שמורות.

## התקנה מהדפדפן (PWA)
האתר מתפרסם ב-GitHub Pages: https://eladkaufman105.github.io/DVLP/ . ב-Chrome באנדרואיד: תפריט > "התקנת אפליקציה" (או הכפתור "התקנה כאפליקציה" במסך הבית). האפליקציה עובדת בלי אינטרנט ומופיעה בתפריט השיתוף. הבנייה: `tools/build.sh pwa` (workflow: `.github/workflows/pages.yml`).

## חבילת Lightroom

בקובץ `extras/DVLP-Lightroom-Pack.zip` נמצאים אותם פילמים כפרופילים ל-Lightroom. הקובץ מצורף גם לגרסאות (release) ליד DVLP.apk.
