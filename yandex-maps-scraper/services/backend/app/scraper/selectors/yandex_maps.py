from app.core.config import get_settings


settings = get_settings()


BASE_URL = settings.ya_maps_base_url
GDPR_ACCEPT_ALL = "#gdpr-popup-v3-button-all"
SEARCH_INPUT = "input.input__control, input[aria-label*='Поиск'], input[placeholder*='Поиск'], input[placeholder*='Search']"
RESULTS_PANEL = "[class*='scroll__container'], [aria-label*='Список'], [aria-label*='Results']"
RESULT_ITEMS = "a[href*='/org/']"
RESULT_SNIPPETS = "[class*='search-business-snippet-view'], [class*='search-snippet-view']"
RESULT_TITLE = "[class*='search-business-snippet-view__title']"
RESULT_CATEGORY = "[class*='search-business-snippet-view__category']"
RESULT_ADDRESS = "[class*='search-business-snippet-view__address']"
RESULT_HOURS = "[class*='business-working-status-view']"
RESULT_RATING = "[class*='business-rating-badge-view__rating-text']"
RESULT_REVIEWS_COUNT = "[class*='business-rating-amount-view']"
ORG_TITLE = "h1, [class*='card-title-view__title']"
ORG_ADDRESS = "[class*='business-contacts-view__address'], [class*='card-address-view']"
ORG_CATEGORY = "[class*='business-card-title-view__category'], [class*='card-title-view__subtitle']"
ORG_RATING = "[class*='business-rating-badge-view__rating-text'], [class*='business-summary-rating-badge-view__rating-text']"
ORG_PHONE = "[class*='card-phones-view__number'] [itemprop='telephone']"
ORG_WEBSITE = "[class*='business-urls-view__link'][itemprop='url']"
ORG_SOCIAL_LINKS = "[class*='business-contacts-view__social-button'] a[itemprop='sameAs']"
ORG_SHOW_CONTACTS = "button span:text-is('Показать контакты'), button:text-is('Показать контакты')"
ORG_HOURS = "[class*='business-card-working-status-view__placeholder'], [class*='business-working-status-view']"
ORG_REVIEWS_COUNT = "[class*='tabs-select-view__title']._name_reviews [class*='tabs-select-view__counter'], [class*='business-rating-with-text-view__count'] [class*='business-rating-amount-view']"
ORG_CATEGORIES = "[class*='orgpage-categories-info-view__item'] .button__text, [class*='search-placemark-title__subtitle-item']"
CAPTCHA_MARKERS = "text=Подтвердите, что запросы отправляли вы, text=Не робот, text=captcha"
CAPTCHA_URL_MARKERS = ("showcaptcha", "/captcha")
