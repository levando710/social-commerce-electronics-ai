package com.techmarket.upload.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.upload.dto.UploadResult;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartHttpServletRequest;
import org.springframework.web.multipart.MultipartFile;

import java.util.ArrayList;
import java.util.List;

@Tag(name = "Upload")
@RestController
@RequestMapping("/api/v1/uploads")
public class UploadController {

    private final UploadService uploadService;

    public UploadController(UploadService uploadService) {
        this.uploadService = uploadService;
    }

    @Operation(summary = "UPL-01 Upload ảnh", description = "multipart: files (hoặc files[]), purpose. "
            + "400 TOO_MANY_FILES/VALIDATION_ERROR, 413 FILE_TOO_LARGE, 415 UNSUPPORTED_FILE_TYPE")
    @PostMapping(value = "/images", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ApiResponse<List<UploadResult>> upload(@CurrentUser AuthUser user,
                                                  @RequestParam("purpose") UploadPurpose purpose,
                                                  MultipartHttpServletRequest request) {
        List<MultipartFile> files = new ArrayList<>(request.getFiles("files"));
        files.addAll(request.getFiles("files[]"));
        return ApiResponse.ok(uploadService.upload(user.id(), user.isAdmin(), purpose, files));
    }
}
