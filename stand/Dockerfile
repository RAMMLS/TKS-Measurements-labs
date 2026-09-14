FROM i386/debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    wine wine32 xvfb x11vnc fluxbox novnc websockify xfonts-base fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
ENV DISPLAY=:99 WINEARCH=win32 WINEPREFIX=/state/wine WINEDEBUG=-all
RUN apt-get update && apt-get install -y --no-install-recommends locales \
    && localedef -i ru_RU -f UTF-8 ru_RU.UTF-8 \
    && rm -rf /var/lib/apt/lists/*
ENV LANG=ru_RU.UTF-8
CMD ["bash", "/task-scripts/start_stand_container.sh"]
