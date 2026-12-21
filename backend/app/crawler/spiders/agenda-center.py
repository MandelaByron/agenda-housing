
import re
from datetime import datetime

import pymupdf
import scrapy
import structlog

from app.core.config import scrapy_data_folder, scrapy_logs_folder
from app.crawler.extractors import extract_html_text
from app.crawler.items import CrawlerItem
from app.crawler.utils import contains_target_word, find_keyword_matches, parse_meeting_date

log = structlog.get_logger()



class agendaCenterSpider(scrapy.Spider):
    name = "agendaCenter"

    data_path = scrapy_data_folder() / "agenda-center.json"

    logs_path = scrapy_logs_folder() / "agenda-center.log"
    
    custom_settings = {
    'FEEDS': {
        data_path: {
            'format': 'json',
            'indent': 2,
            'overwrite': True
        }
    },
    "LOG_FILE": logs_path,
    "LOG_LEVEL": 'INFO',   
    
}    
    
    async def start(self):
        # Get the first day of the current month in MM/DD/YYYY format
        #start_date = datetime.now().replace(day=1).strftime("%m/%d/%Y")
        start_date = datetime.now().replace(month=1, day=1).strftime("%m/%d/%Y")

        base_urls = [
            #'https://www.campbellca.gov/AgendaCenter/Search/?term=&CIDs=10',
            'https://www.woodsideca.gov/AgendaCenter/Search/?term=&CIDs=2',
            #'https://www.hillsborough.net/AgendaCenter/Search/?term=&CIDs=3',
            #'https://www.sanbruno.ca.gov/AgendaCenter/Search/?term=&CIDs=17',
            #'https://www.saratoga.ca.us/AgendaCenter/Search/?term=&CIDs=13',
        ]

        for base_url in base_urls:
            full_url = f"{base_url}&startDate={start_date}&endDate=&dateRange=&dateSelector="
            yield scrapy.Request(url=full_url, callback=self.parse)

    

    
    def extract_city_name(self, title):
        if not title:
            return None
        parts = title.split("•")
        if len(parts) >= 2:
            return parts[1].strip()
        return None

    def _build_source_key(self, city: str | None) -> str:
        if not city:
            return "agenda-center"
        city_name = city.split(",")[0].strip().lower()
        slug = re.sub(r"[^a-z0-9]+", "-", city_name).strip("-")
        return f"agenda-center-{slug}" if slug else "agenda-center"

    def parse(self, response):

        rows = response.xpath('//tr[contains(@class, "catAgendaRow")]')

        page_title = (response.css("title::text").get() or "").strip()
        city = self.extract_city_name(page_title) or ""
        source_key = self._build_source_key(city)

        for row in rows:

            raw_title = row.xpath('.//p/a/text()').get() or ""
            title = raw_title.replace('(PDF)', '').strip()
            raw_date = row.xpath('.//h3/strong/@aria-label').get() or ""
            date_str = raw_date.replace('Agenda for', '').strip()
            meeting_date = parse_meeting_date(date_str)
            agenda_html_link = row.xpath('.//p/a/@href').get()
            if agenda_html_link:
                agenda_link = response.urljoin(agenda_html_link)

                response_items = {
                    "source_key": source_key,
                    "city": city,
                    "title": title,
                    "date": meeting_date,
                    "document_source": agenda_link,
                }
                if 'html' in agenda_html_link.lower():
                    yield scrapy.Request(url=agenda_link, meta={'items': response_items}, callback=self.parse_html_data)
                else:
                    pass
                    #yield scrapy.Request(url=agenda_link, meta={'items': response_items}, callback=self.parse_pdf_data)
   
    def parse_pdf_data(self, response):
        self.logger.info("Parsing PDF: %s", response.url)

        meta = response.meta["items"]
      
        pdf_text = self.extract_text_from_pdf(response)
        
        relevant_items = self.extract_relevant_items(pdf_text)

        if relevant_items:
            yield CrawlerItem(
                city=meta["city"],
                title=meta["title"],
                date=meta["date"],
                url=response.url,
                agenda_items=relevant_items,
            )
    
    def extract_text_from_pdf(self,response):
        try:
            
            pdf_document = pymupdf.open(stream=response.body)
            text_list = []
            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                text_list.append(page.get_text().strip())
            pdf_document.close()
            # Join text from all pages with a double newline to ensure separation
            text = "\n\n".join(text_list)
            return text
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            return ""
        
    def extract_relevant_items(self, text):
        # Regular expression pattern to match agenda items
        item_pattern = re.compile(r'[^.!?]*[.!?]', re.DOTALL | re.MULTILINE)
        
        # Find all matches using the pattern
        agenda_items = re.findall(item_pattern, text)
        
        # Format the matches into a list of agenda items
        items = []
        for match in agenda_items:
            
            items.append(match.strip())

        relevant_items = []
        for item in items:
            cleaned = re.sub(r'\s+', ' ', item).strip()

            if contains_target_word(cleaned):
                relevant_items.append(cleaned)
        # Filter items based on containing target words
        #relevant_items = [re.sub(r'\s+', ' ', item).strip() for item in items if self.contains_target_word(item)]
        return relevant_items
    
    def parse_html_data(self, response):
        self.logger.info("Parsing HTML: %s", response.url)
        meta = response.meta["items"]

        agenda_text = extract_html_text(response.text)
        matched_keywords = find_keyword_matches(agenda_text)

        yield CrawlerItem(
            source_key=meta["source_key"],
            city=meta["city"],
            meeting_title=meta["title"],
            meeting_date=meta["date"],
            document_url=response.url,
            document_type="html",
            text=agenda_text,
            matched_keywords=matched_keywords,
        )
