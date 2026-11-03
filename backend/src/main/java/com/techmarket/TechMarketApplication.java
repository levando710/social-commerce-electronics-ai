package com.techmarket;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class TechMarketApplication {

    public static void main(String[] args) {
        SpringApplication.run(TechMarketApplication.class, args);
    }
}
