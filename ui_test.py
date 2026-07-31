import asyncio
from playwright.async_api import async_playwright
import os

async def run():
    print("Starting Playwright UI test...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # 1. Navigate to the upload page
        print("Navigating to http://localhost:5173/upload")
        await page.goto("http://localhost:5173/upload")
        
        # 2. Upload the file
        pdf_path = os.path.abspath(r"C:\Users\ZEENAT\pharma-ai-qms\docs\01_broken_tablets.pdf")
        print(f"Uploading file: {pdf_path}")
        
        # Find the hidden input file and set the file
        await page.locator("input[type=file]").set_input_files(pdf_path)
        
        # 3. Wait for AI processing
        print("Waiting for AI pipeline to process (this may take up to 30 seconds)...")
        try:
            # "Ready to Submit" badge appears when analysis finishes
            await page.wait_for_selector("text=Ready to Submit", timeout=40000)
            print("AI Analysis complete!")
        except Exception as e:
            print("Failed to complete AI Analysis.")
            await page.screenshot(path="error_screenshot_analysis.png")
            await browser.close()
            return
            
        # 4. Submit the complaint
        print("Clicking 'Submit Complaint'...")
        await page.click("text=Submit Complaint")
        
        # 5. Wait for redirect
        print("Waiting for redirection to details page...")
        try:
            await page.wait_for_url("**/complaint/*", timeout=10000)
            print("Successfully redirected to Complaint Details page!")
        except Exception as e:
            print("Failed to redirect.")
            await page.screenshot(path="error_screenshot_redirect.png")
            await browser.close()
            return
            
        # 6. Verify Record Verification Decision panel
        print("Checking for 'Record Verification Decision' panel...")
        try:
            # Look for the exact text on the details page
            await page.wait_for_selector("text=Record Verification Decision", timeout=5000)
            print("SUCCESS: 'Record Verification Decision' panel is visible.")
        except Exception as e:
            print("ERROR: 'Record Verification Decision' panel is MISSING.")
            await page.screenshot(path="error_screenshot_panel.png")
            
        await browser.close()
        print("Test completed.")

if __name__ == "__main__":
    asyncio.run(run())
