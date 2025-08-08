from dataclasses import dataclass

@dataclass
class Settings:
    url: str
    proxies_path: str
    emails_path: str
    concurrency: int = 5                  # max browsers at once
    headless: bool = True                 # run without a window
    humanize: bool | float = False        # enable human-like cursor (False|True|seconds)
    disable_coop: bool = False            # allow cross-origin iframe clicks if needed
    block_images: bool = False            # save proxy bandwidth
    navigation_timeout_ms: int = 60000    # page.goto timeout
    retries: int = 1                      # retry a failing job up to N extra times
