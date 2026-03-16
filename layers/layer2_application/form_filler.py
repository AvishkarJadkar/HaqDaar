import asyncio
import logging
from playwright.async_api import async_playwright
from core.state import UserProfile

logger = logging.getLogger(__name__)

class AsyncFormFiller:
    def __init__(self, headless=True):
        self.headless = headless
        
    async def fill_application(self, profile: dict, scheme: dict) -> dict:
        """
        Navigates to the required portal and fills the application autonomously.
        Targeting the mock portal for verification.
        """
        # For testing, we use our local mock portal
        portal_url = "http://localhost:8000/mock-portal"
        
        logger.info(f"Starting autonomous form fill at {portal_url}")
        
        async with async_playwright() as p:
            # Note: setting headless=False during dev/demo makes it 'wow' the user
            browser = await p.chromium.launch(headless=self.headless)
            page = await browser.new_page()
            
            try:
                await page.goto(portal_url, wait_until="networkidle")
                
                # Fill the form using CSS selectors from the mock portal
                await page.fill("#fullName", profile.get("name") or "Test User")
                await page.fill("#age", str(profile.get("age") or 30))
                await page.select_option("#gender", profile.get("gender") or "female")
                await page.select_option("#state", profile.get("state") or "MH")
                await page.fill("#income", str(profile.get("income_annual") or 20000))
                
                # Take a screenshot before submitting for verification
                # screenshot_path = f"screenshots/before_submit_{profile.get('user_id')}.png"
                # await page.screenshot(path=screenshot_path)
                
                # Click submit
                await page.click("#submitBtn")
                
                # Wait for success message and extract ACK
                await page.wait_for_selector("#successMsg", state="visible")
                ack_number = await page.inner_text("#ackNumber")
                
                logger.info(f"Form submission successful. ACK: {ack_number}")
                
                return {
                    "status": "SUCCESS",
                    "acknowledgement_number": ack_number,
                    "message": f"Successfully applied for {scheme.get('name')}. Reference: {ack_number}."
                }
                
            except Exception as e:
                logger.error(f"Playwright automation failed: {e}")
                return {"status": "FAILED", "reason": str(e)}
            finally:
                await browser.close()
