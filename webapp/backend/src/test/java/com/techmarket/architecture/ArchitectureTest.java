package com.techmarket.architecture;

import com.techmarket.common.util.TimeProvider;
import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.lang.ArchRule;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.stereotype.Repository;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.time.LocalDateTime;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.library.GeneralCodingRules.NO_CLASSES_SHOULD_ACCESS_STANDARD_STREAMS;
import static com.tngtech.archunit.library.GeneralCodingRules.NO_CLASSES_SHOULD_USE_FIELD_INJECTION;
import static com.tngtech.archunit.library.GeneralCodingRules.NO_CLASSES_SHOULD_USE_JAVA_UTIL_LOGGING;

/** Quy ước kiến trúc: controller → service → repository; thời gian qua TimeProvider; constructor injection. */
class ArchitectureTest {

    private static JavaClasses classes;

    @BeforeAll
    static void importClasses() {
        classes = new ClassFileImporter()
                .withImportOption(ImportOption.Predefined.DO_NOT_INCLUDE_TESTS)
                .importPackages("com.techmarket");
    }

    @Test
    void restControllersLiveInControllerPackages() {
        classes().that().areAnnotatedWith(RestController.class)
                .should().resideInAPackage("com.techmarket..controller..")
                .check(classes);
    }

    @Test
    void controllersDoNotTouchRepositoriesDirectly() {
        noClasses().that().resideInAPackage("com.techmarket..controller..")
                .should().dependOnClassesThat().resideInAPackage("com.techmarket..repository..")
                .check(classes);
    }

    @Test
    void servicesAndRepositoriesDoNotDependOnWebLayer() {
        noClasses().that().resideInAnyPackage("..service..", "..repository..")
                .should().dependOnClassesThat().resideInAPackage("com.techmarket..controller..")
                .check(classes);
    }

    @Test
    void repositoriesDoNotDependOnServices() {
        noClasses().that().resideInAPackage("com.techmarket..repository..")
                .should().dependOnClassesThat().resideInAPackage("com.techmarket..service..")
                .check(classes);
    }

    @Test
    void jdbcRepositoriesLiveInRepositoryPackages() {
        classes().that().areAnnotatedWith(Repository.class)
                .should().resideInAPackage("com.techmarket..repository..")
                .check(classes);
    }

    /** Hạ tầng dùng chung không gọi ngược controller/repository của module nghiệp vụ. */
    @Test
    void commonDoesNotReachIntoFeatureLayers() {
        noClasses().that().resideInAPackage("com.techmarket.common..")
                .should().dependOnClassesThat().resideInAnyPackage("com.techmarket..controller..", "com.techmarket..repository..")
                .check(classes);
    }

    /** Mọi "bây giờ" lấy từ TimeProvider để test tua được đồng hồ. */
    @Test
    void currentTimeComesFromTimeProvider() {
        ArchRule rule = noClasses().that().doNotBelongToAnyOf(TimeProvider.class)
                .should().callMethod(Instant.class, "now")
                .orShould().callMethod(LocalDateTime.class, "now")
                .because("dùng TimeProvider.now() (MutableClock trong test)");
        rule.check(classes);
    }

    @Test
    void generalCodingRules() {
        NO_CLASSES_SHOULD_USE_FIELD_INJECTION.check(classes);
        NO_CLASSES_SHOULD_USE_JAVA_UTIL_LOGGING.check(classes);
        NO_CLASSES_SHOULD_ACCESS_STANDARD_STREAMS.check(classes);
    }
}
