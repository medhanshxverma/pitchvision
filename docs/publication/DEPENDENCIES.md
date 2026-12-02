# Software distributions

The publication ships Python source, browser JavaScript and a licensed font subset. It does not vendor Python wheels or FFmpeg, Chrome or Node executables. The inference environment used Python 3.12 on Linux CPU. The table records the installed versions used for this audit unless noted. Binary wheels can contain additional notices. Preserve the notices distributed with the exact upstream binary if repackaging it.

| Component | Version checked | Upstream terms |
|---|---|---|
| Ultralytics | 8.3.228 | [AGPL-3.0](https://github.com/ultralytics/ultralytics/blob/main/LICENSE) |
| PyTorch / torchvision | 2.7.1+cpu / 0.22.1+cpu | [BSD-3-Clause and component notices](https://github.com/pytorch/pytorch/blob/main/LICENSE) · [torchvision BSD](https://github.com/pytorch/vision/blob/main/LICENSE) |
| lap | 0.5.12 | [BSD-2-Clause](https://pypi.org/project/lap/0.5.12/) |
| OpenCV Python wheel | 4.11.0.86 | [Wrapper MIT, OpenCV Apache-2.0 and bundled third-party notices](https://github.com/opencv/opencv-python#licensing) |
| NumPy, pandas, SciPy | 2.3.5, 2.2.3, 1.17.1 | [NumPy BSD](https://numpy.org/doc/stable/license.html) · [pandas BSD](https://github.com/pandas-dev/pandas/blob/main/LICENSE) · [SciPy BSD](https://github.com/scipy/scipy/blob/main/LICENSE.txt) |
| Matplotlib / Plotly.py | 3.10.9 / 6.4.0 | [Matplotlib PSF-based license](https://matplotlib.org/stable/project/license.html) · [Plotly MIT](https://github.com/plotly/plotly.py/blob/main/LICENSE.txt) |
| Streamlit / Requests | 1.51.0 / 2.34.2 | [Streamlit Apache-2.0](https://github.com/streamlit/streamlit/blob/develop/LICENSE) · [Requests Apache-2.0](https://github.com/psf/requests/blob/main/LICENSE) |
| motmetrics / kagglehub | 1.4.0 / 1.0.3 | [motmetrics MIT](https://github.com/cheind/py-motmetrics/blob/develop/LICENSE) · [kagglehub Apache-2.0](https://github.com/Kaggle/kagglehub/blob/main/LICENSE) |
| pytest / Playwright Python | 8.4.2 / 1.62.0 (browser runner environment) | [pytest MIT](https://docs.pytest.org/en/stable/license.html) · [Playwright Apache-2.0](https://github.com/microsoft/playwright-python/blob/main/LICENSE) |
| Pillow / setuptools | 12.3.0 / 78.1.0 | [Pillow MIT-CMU](https://pillow.readthedocs.io/en/stable/about.html#license) · [setuptools MIT](https://github.com/pypa/setuptools) |
| DejaVu Sans navigation symbols | Subset in web/fonts | [Complete font notice](../../web/fonts/LICENSE-DejaVu.txt) |
| FFmpeg, Chromium and Node | External executables | [FFmpeg LGPL/GPL by build](https://ffmpeg.org/legal.html) · [Chromium notices](https://www.chromium.org/chromium-projects/) · [Node MIT and bundled notices](https://github.com/nodejs/node/blob/main/LICENSE) |

[Resolved Linux environment and distribution metadata](python-environment.csv). This inventory also includes build and transitive dependencies. It records package metadata and license classifiers verbatim where available. Consult the installed distribution’s own license files for components that report no short expression.
