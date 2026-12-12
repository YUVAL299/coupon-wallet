"""Every Hebrew text the bot sends, in one place.

Handlers never contain user-facing strings, which keeps wording consistent and
makes adding English later a matter of adding a second catalogue.
"""

WELCOME = (
    "שלום {name}! 👋\n"
    "אני ארנק הקופונים שלך.\n\n"
    "שלחו לי קופון כהודעה או כתמונה, ואני אשמור אותו ואזכיר לכם לפני שהוא פג תוקף.\n\n"
    "/list – הקופונים שלי\n"
    "/help – עזרה"
)
HELP = (
    "איך משתמשים:\n"
    "• העבירו אליי הודעה עם קופון או שלחו צילום שלו.\n"
    "• אשלח סיכום ותוכלו לאשר שמירה.\n"
    "• /list מציג את הקופונים הפעילים, עם כפתורים לסימון כמנוצל או מחיקה."
)
NOT_INVITED = "הבוט פתוח כרגע בהזמנה בלבד. אם קיבלתם קוד הזמנה, שלחו: /start הקוד"
INVALID_INVITE = "קוד ההזמנה לא תקין, כבר נוצל או שפג תוקפו."
INVITE_CREATED = (
    "קוד הזמנה חדש: <code>{code}</code>\n"
    "תקף לשבוע ולשימוש אחד. החבר/ה שולח/ת לבוט:\n"
    "<code>/start {code}</code>"
)
ADMIN_ONLY = "רק מנהלים יכולים ליצור הזמנות."

READING = "קורא את הקופון… ⏳"
NOT_A_COUPON = "לא הצלחתי לזהות כאן קופון. נסו לשלוח את ההודעה המקורית או צילום ברור יותר."
EXTRACTION_FAILED = "משהו השתבש בקריאת הקופון. נסו שוב בעוד רגע."
RATE_LIMITED = "שלחתם הרבה קופונים בזמן קצר. נסו שוב בעוד כמה דקות."
UNSUPPORTED = "אפשר לשלוח לי טקסט או תמונה של קופון."
IMAGE_TOO_LARGE = "התמונה גדולה מדי. נסו לשלוח צילום מסך."

CONFIRM_TITLE = "מצאתי קופון:"
CONFIRM_QUESTION = "לשמור?"
WARN_LOW_CONFIDENCE = "⚠️ לא הייתי בטוח בכל הפרטים, כדאי לבדוק."
WARN_DUPLICATE = "⚠️ נראה שכבר שמרתם קופון זהה."
WARN_EXPIRED = "⚠️ לפי התאריך, הקופון כבר פג תוקף."
SAVED = "נשמר ✅"
DISCARDED = "בוטל."
DRAFT_GONE = "הטיוטה כבר לא זמינה, שלחו את הקופון שוב."

LIST_EMPTY = "אין לכם קופונים פעילים. שלחו לי קופון כדי להתחיל."
LIST_TITLE = "הקופונים הפעילים שלכם ({count}):"
MARKED_USED = "סומן כמנוצל ✅"
CONFIRM_DELETE = "למחוק את הקופון?"
DELETED = "נמחק 🗑️"
NOT_FOUND = "הקופון לא נמצא."
ALREADY_CHANGED = "הקופון כבר לא פעיל."

BTN_SAVE = "שמירה ✅"
BTN_DISCARD = "ביטול ✖️"
BTN_USED = "ניצלתי ✅"
BTN_DELETE = "מחיקה 🗑️"
BTN_CONFIRM_DELETE = "כן, למחוק"
BTN_KEEP = "לא"

FIELD_STORE = "חנות"
FIELD_VALUE = "שווי"
FIELD_CODE = "קוד"
FIELD_EXPIRES = "בתוקף עד"
FIELD_CONDITIONS = "תנאים"
NO_EXPIRY = "ללא תאריך"
EXPIRES_TODAY = "היום!"
EXPIRES_TOMORROW = "מחר"
EXPIRES_IN_DAYS = "בעוד {days} ימים"
EXPIRED_AGO = "פג תוקף"
