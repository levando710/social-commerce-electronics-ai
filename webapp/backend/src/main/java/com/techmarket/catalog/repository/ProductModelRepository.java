package com.techmarket.catalog.repository;

import com.techmarket.catalog.entity.ProductModel;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ProductModelRepository extends JpaRepository<ProductModel, Long> {

    boolean existsByCategoryId(Long categoryId);

    boolean existsByBrandId(Long brandId);
}
