package com.techmarket.catalog.dto;

import java.util.List;

public final class CatalogDtos {

    private CatalogDtos() {
    }

    public record CategoryNode(long id, String name, String slug, List<CategoryNode> children) {
    }

    public record BrandItem(long id, String name, String logoUrl) {
    }

    public record ModelItem(long id, String name, Short releaseYear) {
    }

    public record CategoryRef(long id, String name, String slug) {
    }
}
