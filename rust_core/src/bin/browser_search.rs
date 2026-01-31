use headless_chrome::{Browser, LaunchOptions};
use std::error::Error;
use std::time::Duration;

fn main() -> Result<(), Box<dyn Error>> {
    let chrome_path = std::path::PathBuf::from("/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/.playwright-browsers/chromium-1169/chrome-linux/chrome");
    
    println!("Launching browser using: {:?}", chrome_path);
    let options = LaunchOptions::default_builder()
        .path(Some(chrome_path))
        .headless(true)
        .build()?;

    let browser = Browser::new(options)?;
    let tab = browser.new_tab()?;

    println!("Navigating to DuckDuckGo...");
    tab.navigate_to("https://duckduckgo.com")?;
    tab.wait_until_navigated()?;

    println!("Performing search...");
    let element = tab.wait_for_element("input[name='q']")?;
    element.type_into("Fusion Swarms Of Agents")?;
    tab.press_key("Enter")?;

    println!("Waiting for results...");
    std::thread::sleep(Duration::from_secs(5));

    println!("Capturing screenshot...");
    let png_data = tab.capture_screenshot(
        headless_chrome::protocol::cdp::Page::CaptureScreenshotFormatOption::Png,
        None,
        None,
        true
    )?;

    let path = "/tmp/rust_search_verified.png";
    std::fs::write(path, png_data)?;
    println!("SUCCESS: Screenshot saved to {}", path);

    Ok(())
}
