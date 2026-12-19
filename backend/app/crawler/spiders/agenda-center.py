import scrapy
import re
import pymupdf
from app.crawler.items import CrawlerItem
from app.crawler.settings import PROJECT_DIR
from app.crawler.utils import contains_target_word, highlight_keywords
import os
from bs4 import BeautifulSoup
from datetime import datetime 

data_path = os.path.join(PROJECT_DIR, 'data/agendaCenter_data.csv')
logs_path = os.path.join(PROJECT_DIR, 'logs/agendaCenter.log')

class agendaCenterSpider(scrapy.Spider):
    name = "agendaCenter"
    
    custom_settings = {
    'FEEDS': {
        data_path: {
            'format': 'csv',
            'overwrite': True
        }
    },
    "LOG_FILE": logs_path,
    "LOG_LEVEL": 'INFO',   
    
}    
    
    def start_requests(self):
        # Get the first day of the current month in MM/DD/YYYY format
        start_date = datetime.now().replace(day=1).strftime("%m/%d/%Y")

        base_urls = [
            'https://www.campbellca.gov/AgendaCenter/Search/?term=&CIDs=10',
            'https://www.woodsideca.gov/AgendaCenter/Search/?term=&CIDs=2',
            'https://www.hillsborough.net/AgendaCenter/Search/?term=&CIDs=3',
            'https://www.sanbruno.ca.gov/AgendaCenter/Search/?term=&CIDs=17',
            'https://www.saratoga.ca.us/AgendaCenter/Search/?term=&CIDs=13',
        ]

        for base_url in base_urls:
            full_url = f"{base_url}&startDate={start_date}&endDate=&dateRange=&dateSelector="
            yield scrapy.Request(url=full_url, callback=self.parse)

    

    
    def extract_city_name(self, title):
        parts = title.split("•")
        if len(parts) >= 2:
            return parts[1].strip()
        return None

    def parse(self, response):

        rows = response.xpath('//tr[contains(@class, "catAgendaRow")]')
        
        city = self.extract_city_name(response.css('title::text').get().strip()) 
        
        for row in rows:
            title = row.xpath('.//p/a/text()').get().strip().replace('(PDF)','')
            date = row.xpath('.//h3/strong/@aria-label').get().replace('Agenda for','').strip()
            agenda_html_link = row.xpath('.//p/a/@href').get()
            if agenda_html_link:
                agenda_link = response.urljoin(agenda_html_link)
                               
                response_items = {
                    "city": city,
                    "title": title,
                    "date":date,
                    'link': agenda_link
                }
                if 'html' in agenda_html_link:
                    yield scrapy.Request(url=agenda_link, meta= {'items': response_items}, callback=self.parse_html_data)
                else:
                    yield scrapy.Request(url=agenda_link, meta= {'items': response_items}, callback=self.parse_pdf_data)

    
    def parse_pdf_data(self, response):
        agenda_items = CrawlerItem()
        
        items = response.meta.get('items')
        
        pdf_text = self.extract_text_from_pdf(response)
        
        relevant_items = self.extract_relevant_items(pdf_text)

        if relevant_items:
            
            agenda_items['city'] = items['city']
            agenda_items['title'] = items['title']
            agenda_items['date'] = items['date']
            agenda_items['url'] = response.url
            
            for counter,i in enumerate(relevant_items, start=1):
                if counter <=10:
                    agenda_items[f'agenda{counter}'] = i
                
            yield agenda_items
    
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
                relevant_items.append(highlight_keywords(cleaned))
        # Filter items based on containing target words
        #relevant_items = [re.sub(r'\s+', ' ', item).strip() for item in items if self.contains_target_word(item)]
        return relevant_items
    
    def parse_html_data(self, response):
                
        agenda_items = AgendaitemsItem()
        items = response.meta.get("items")


        #agenda_text = response.text
        
        soup = BeautifulSoup(response.body,'lxml')
        
        agenda_text = soup.text

        item_pattern = re.compile(r'[^.!?]*[.!?]', re.DOTALL | re.MULTILINE)

        # Find all agenda items
        agenda_items_data = re.findall(item_pattern, agenda_text)

        #relevant_items = [re.sub(r'\s+', ' ', item).strip() for item in agenda_items_data if self.contains_target_word(item)]

        relevant_items = []
        for item in agenda_items_data:
            cleaned = re.sub(r'\s+', ' ', item).strip()
            if contains_target_word(cleaned):
                relevant_items.append(highlight_keywords(cleaned))

        if relevant_items:
            agenda_items['city'] = items['city']
            agenda_items['title'] = items['title']
            agenda_items['date'] = items['date']
            agenda_items['url'] = response.url
            
            for counter,i in enumerate(relevant_items, start=1):
                if counter <=10:
                    agenda_items[f'agenda{counter}'] = i
                
            yield agenda_items