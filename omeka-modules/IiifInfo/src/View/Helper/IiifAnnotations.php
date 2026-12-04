<?php declare(strict_types=1);

namespace IiifInfo\View\Helper;

use Laminas\View\Helper\AbstractHelper;
use Omeka\Api\Representation\ItemRepresentation;

/**
 * data/annotations.json 에서 아이템의 주석 묶음을 꺼낸다(키 = 아이템의 dcterms:identifier).
 * 묶음: canvases {미디어 순서(0부터): [{label, text, xywh}]}, source {canvas, label}(원문 쪽 캔버스).
 */
class IiifAnnotations extends AbstractHelper
{
    protected static ?array $data = null;

    public static function forItem(ItemRepresentation $item): ?array
    {
        if (self::$data === null) {
            $file = dirname(__DIR__, 3) . '/data/annotations.json';
            self::$data = is_readable($file) ? (json_decode((string) file_get_contents($file), true) ?: []) : [];
        }
        $ident = $item->value('dcterms:identifier');
        return $ident ? (self::$data[(string) $ident] ?? null) : null;
    }

    public function __invoke(ItemRepresentation $item): ?array
    {
        return self::forItem($item);
    }
}
