use headless_chrome::{Browser, LaunchOptions};
use std::error::Error;
use std::time::Duration;

fn main() -> Result<(), Box<dyn Error>> {
    let chrome_path = std::path::PathBuf::from("/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/.playwright-browsers/chromium-1169/chrome-linux/chrome");
    
    let options = LaunchOptions::default_builder()
        .path(Some(chrome_path))
        .headless(true)
        .build()?;

    let browser = Browser::new(options)?;
    let tab = browser.new_tab()?;

    println!("STEP 1: Navigating directly to Google Image search for Worf...");
    // Using a direct search URL to avoid interaction issues and malformed relative paths
    let search_url = "https://www.google.com/search?q=Star+Trek+Worf+Klingon&tbm=isch";
    tab.navigate_to(search_url)?;
    tab.wait_until_navigated()?;

    println!("STEP 2: Waiting for images to render...");
    std::thread::sleep(Duration::from_secs(7));

    println!("STEP 3: Capturing search results...");
    let png_data = tab.capture_screenshot(
        headless_chrome::protocol::cdp::Page::CaptureScreenshotFormatOption::Png,
        None,
        None,
        true
    )?;

    let path = "/tmp/worf_search_result.png";
    std::fs::write(path, png_data)?;
    println!("SUCCESS: Image captured to {}", path);

    Ok(())
}
