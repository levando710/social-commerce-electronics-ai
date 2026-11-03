# ---- build ----
FROM eclipse-temurin:21-jdk AS build
WORKDIR /src
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN chmod +x mvnw && ./mvnw -q -B dependency:go-offline
COPY src src
# Checkstyle/JaCoCo/Spotless chạy ở "mvn verify" (CI, máy dev), không cần lúc đóng gói image
RUN ./mvnw -q -B package -DskipTests -Dcheckstyle.skip -Djacoco.skip

# ---- run ----
FROM eclipse-temurin:21-jre-jammy
# font cho Java2D (ảnh của DemoDataSeeder có chữ tiếng Việt)
RUN apt-get update && apt-get install -y --no-install-recommends fontconfig fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN groupadd --system app && useradd --system --gid app --home /app app \
    && mkdir -p /app/uploads && chown -R app:app /app
WORKDIR /app
COPY --from=build --chown=app:app /src/target/techmarket-backend-*.jar app.jar
USER app
EXPOSE 8080 8081
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-Duser.timezone=UTC", "-jar", "/app/app.jar"]
