<?php declare(strict_types=1);

namespace IiifInfo;

return [
    'view_manager' => [
        'template_path_stack' => [
            dirname(__DIR__) . '/view',
        ],
    ],
    'view_helpers' => [
        'invokables' => [
            'iiifAnnotations' => View\Helper\IiifAnnotations::class,
        ],
    ],
];
