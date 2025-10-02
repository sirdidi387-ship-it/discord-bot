# Usa un'immagine Node.js ufficiale come base
FROM node:18

# Installa le dipendenze di sistema per canvas
RUN apt-get update && apt-get install -y \
    libcairo2-dev \
    libpango1.0-dev \
    libjpeg-dev \
    libgif-dev \
    librsvg2-dev

# Imposta la directory di lavoro all'interno del container
WORKDIR /usr/src/app

# Copia i file package.json e package-lock.json (se esiste) nel container
COPY package*.json ./

# Installa le dipendenze del progetto
RUN npm install

# Copia tutti i file del progetto nel container
COPY . .

# Comando per avviare il bot
CMD ["node", "index.js"]
