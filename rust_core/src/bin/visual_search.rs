use headless_chrome::{Browser, LaunchOptions};
use std::error::Error;
use std::time::Duration;
use std::fs;

fn main() -> Result<(), Box<dyn Error>> {
    let chrome_path = std::path::PathBuf::from("/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/.playwright-browsers/chromium-1169/chrome-linux/chrome");
    
    let options = LaunchOptions::default_builder()
        .path(Some(chrome_path))
        .headless(true)
        .window_size(Some((1280, 800)))
        .build()?;

    let browser = Browser::new(options)?;
    let tab = browser.new_tab()?;

    let take_ss = |tab: &std::sync::Arc<headless_chrome::Tab>, name: &str| -> Result<(), Box<dyn Error>> {
        let png_data = tab.capture_screenshot(
            headless_chrome::protocol::cdp::Page::CaptureScreenshotFormatOption::Png,
            None,
            None,
            true
        )?;
        fs::write(format!("/tmp/{}.png", name), png_data)?;
        println!("Visual log saved: /tmp/{}.png", name);
        Ok(())
    };

    println!("STEP 1: Accessing Google Home");
    tab.navigate_to("https://www.google.com")?;
    tab.wait_until_navigated()?;
    std::thread::sleep(Duration::from_secs(2));
    take_ss(&tab, "step1_home")?;

    println!("STEP 2: Searching for 'startreck'");
    tab.navigate_to("https://www.google.com/search?q=startreck")?;
    tab.wait_until_navigated()?;
    std::thread::sleep(Duration::from_secs(3));
    take_ss(&tab, "step2_search")?;

    println!("STEP 3: Switching to Image Results");
    tab.navigate_to("https://www.google.com/search?q=startreck&tbm=isch")?;
    tab.wait_until_navigated()?;
    std::thread::sleep(Duration::from_secs(3));
    take_ss(&tab, "step3_images")?;

    println!("STEP 4: Finding 'warf the clingong'");
    tab.navigate_to("https://www.google.com/search?q=warf+the+clingong&tbm=isch")?;
    tab.wait_until_navigated()?;
    std::thread::sleep(Duration::from_secs(5));
    take_ss(&tab, "step4_warf")?;

    println!("PROCESS_COMPLETE");
    Ok(())
}
