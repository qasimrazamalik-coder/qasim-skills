# Magento 2 Shipping Carrier Development

## Carrier Model Overview

Shipping carriers in Magento 2 provide shipping rate calculation, label generation, and shipment tracking. Carriers extend either `AbstractCarrier` (for basic rate-only carriers) or `AbstractCarrierOnline` (for carriers that support label generation and tracking via API).

### Base Classes

| Base class | Use case |
|---|---|
| `Magento\Shipping\Model\Carrier\AbstractCarrier` | Flat rate, table rate, or custom rate calculation without carrier API integration |
| `Magento\Shipping\Model\Carrier\AbstractCarrierOnline` | Full integration with carrier APIs (UPS, FedEx, DHL) including rate requests, label generation, and tracking |

## Carrier Model Implementation

### Basic Carrier (Offline Rates)

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomShipping\Model\Carrier;

use Magento\Framework\App\Config\ScopeConfigInterface;
use Magento\Quote\Model\Quote\Address\RateRequest;
use Magento\Quote\Model\Quote\Address\RateResult\ErrorFactory;
use Magento\Quote\Model\Quote\Address\RateResult\MethodFactory;
use Magento\Shipping\Model\Carrier\AbstractCarrier;
use Magento\Shipping\Model\Carrier\CarrierInterface;
use Magento\Shipping\Model\Rate\ResultFactory;
use Psr\Log\LoggerInterface;

class CustomCarrier extends AbstractCarrier implements CarrierInterface
{
    protected $_code = 'vendorname_customshipping';
    protected $_isFixed = true;

    public function __construct(
        ScopeConfigInterface $scopeConfig,
        ErrorFactory $rateErrorFactory,
        LoggerInterface $logger,
        private readonly ResultFactory $rateResultFactory,
        private readonly MethodFactory $rateMethodFactory,
        array $data = []
    ) {
        parent::__construct($scopeConfig, $rateErrorFactory, $logger, $data);
    }

    public function collectRates(RateRequest $request): \Magento\Shipping\Model\Rate\Result|bool
    {
        if (!$this->getConfigFlag('active')) {
            return false;
        }

        // Check country restrictions
        $allowedCountries = $this->getConfigData('specificcountry');
        if ($allowedCountries && !in_array($request->getDestCountryId(), explode(',', $allowedCountries))) {
            return false;
        }

        // Check minimum order amount
        $minOrderAmount = (float) $this->getConfigData('min_order_amount');
        if ($minOrderAmount > 0 && $request->getPackageValue() < $minOrderAmount) {
            return false;
        }

        $result = $this->rateResultFactory->create();

        // Standard shipping method
        $standardMethod = $this->createMethod(
            'standard',
            $this->getConfigData('standard_title') ?: 'Standard Shipping',
            $this->calculateStandardRate($request)
        );
        $result->append($standardMethod);

        // Express shipping method (optional)
        $expressRate = $this->calculateExpressRate($request);
        if ($expressRate !== null) {
            $expressMethod = $this->createMethod(
                'express',
                $this->getConfigData('express_title') ?: 'Express Shipping',
                $expressRate
            );
            $result->append($expressMethod);
        }

        // Free shipping threshold
        $freeShippingThreshold = (float) $this->getConfigData('free_shipping_threshold');
        if ($freeShippingThreshold > 0 && $request->getPackageValue() >= $freeShippingThreshold) {
            $freeMethod = $this->createMethod(
                'free',
                'Free Shipping',
                0.00
            );
            $result->append($freeMethod);
        }

        return $result;
    }

    public function getAllowedMethods(): array
    {
        return [
            'standard' => $this->getConfigData('standard_title') ?: 'Standard Shipping',
            'express' => $this->getConfigData('express_title') ?: 'Express Shipping',
            'free' => 'Free Shipping',
        ];
    }

    private function createMethod(string $code, string $title, float $price): \Magento\Quote\Model\Quote\Address\RateResult\Method
    {
        $method = $this->rateMethodFactory->create();
        $method->setCarrier($this->_code);
        $method->setCarrierTitle($this->getConfigData('title'));
        $method->setMethod($code);
        $method->setMethodTitle($title);
        $method->setPrice($price);
        $method->setCost($price);

        return $method;
    }

    private function calculateStandardRate(RateRequest $request): float
    {
        $baseRate = (float) $this->getConfigData('standard_rate');
        $perItemRate = (float) $this->getConfigData('per_item_rate');
        $perKgRate = (float) $this->getConfigData('per_kg_rate');

        $total = $baseRate;

        // Per-item charge
        if ($perItemRate > 0) {
            $total += $perItemRate * $request->getPackageQty();
        }

        // Per-kg charge
        if ($perKgRate > 0 && $request->getPackageWeight() > 0) {
            $total += $perKgRate * $request->getPackageWeight();
        }

        return round($total, 2);
    }

    private function calculateExpressRate(RateRequest $request): ?float
    {
        if (!$this->getConfigFlag('express_enabled')) {
            return null;
        }

        $expressMultiplier = (float) $this->getConfigData('express_multiplier') ?: 2.0;

        return round($this->calculateStandardRate($request) * $expressMultiplier, 2);
    }
}
```

## collectRates() Implementation Details

The `collectRates()` method receives a `RateRequest` object containing all the information needed to calculate shipping rates.

### RateRequest Properties

| Property | Getter | Description |
|---|---|---|
| Destination country | `$request->getDestCountryId()` | ISO country code (US, GB, DE) |
| Destination region | `$request->getDestRegionId()` | Region/state ID |
| Destination postcode | `$request->getDestPostcode()` | Postal/ZIP code |
| Destination city | `$request->getDestCity()` | City name |
| Package weight | `$request->getPackageWeight()` | Total weight in configured unit |
| Package value | `$request->getPackageValue()` | Total value of items |
| Package quantity | `$request->getPackageQty()` | Number of items |
| Package height | `$request->getPackageHeight()` | Package height |
| Package width | `$request->getPackageWidth()` | Package width |
| Package depth | `$request->getPackageDepth()` | Package depth |
| Base currency | `$request->getBaseCurrency()` | Store base currency |
| Origin country | `$request->getCountryId()` | Shipping origin country |
| Origin postcode | `$request->getPostcode()` | Shipping origin postcode |
| Free shipping | `$request->getFreeShipping()` | Whether free shipping applies |
| All items | `$request->getAllItems()` | Array of quote items |

### Working with Individual Items

```php
public function collectRates(RateRequest $request): \Magento\Shipping\Model\Rate\Result|bool
{
    $items = $request->getAllItems();

    foreach ($items as $item) {
        // Skip parent items of configurable/bundle products
        if ($item->getParentItem()) {
            continue;
        }

        $product = $item->getProduct();
        $weight = $item->getWeight();
        $qty = $item->getQty();
        $sku = $item->getSku();

        // Check for oversized items
        if ($weight > 70) {
            // Add surcharge or return error
        }
    }
}
```

## Shipping Configuration in system.xml

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Config:etc/system_file.xsd">
    <system>
        <section id="carriers">
            <group id="vendorname_customshipping" translate="label" sortOrder="150"
                   showInDefault="1" showInWebsite="1" showInStore="1">
                <label>Custom Shipping Method</label>
                <field id="active" translate="label" type="select" sortOrder="1"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Enabled</label>
                    <source_model>Magento\Config\Model\Config\Source\Yesno</source_model>
                </field>
                <field id="title" translate="label" type="text" sortOrder="2"
                       showInDefault="1" showInWebsite="1" showInStore="1">
                    <label>Title</label>
                </field>
                <field id="standard_title" translate="label" type="text" sortOrder="3"
                       showInDefault="1" showInWebsite="1" showInStore="1">
                    <label>Standard Method Title</label>
                </field>
                <field id="standard_rate" translate="label" type="text" sortOrder="4"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Base Rate</label>
                    <validate>validate-number validate-zero-or-greater</validate>
                </field>
                <field id="per_item_rate" translate="label" type="text" sortOrder="5"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Per Item Rate</label>
                    <validate>validate-number validate-zero-or-greater</validate>
                </field>
                <field id="per_kg_rate" translate="label" type="text" sortOrder="6"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Per Kg Rate</label>
                    <validate>validate-number validate-zero-or-greater</validate>
                </field>
                <field id="free_shipping_threshold" translate="label comment" type="text" sortOrder="7"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Free Shipping Threshold</label>
                    <comment>Order subtotal for free shipping. Set 0 to disable.</comment>
                    <validate>validate-number validate-zero-or-greater</validate>
                </field>
                <field id="express_enabled" translate="label" type="select" sortOrder="10"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Enable Express Shipping</label>
                    <source_model>Magento\Config\Model\Config\Source\Yesno</source_model>
                </field>
                <field id="express_title" translate="label" type="text" sortOrder="11"
                       showInDefault="1" showInWebsite="1" showInStore="1">
                    <label>Express Method Title</label>
                    <depends>
                        <field id="express_enabled">1</field>
                    </depends>
                </field>
                <field id="express_multiplier" translate="label" type="text" sortOrder="12"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Express Rate Multiplier</label>
                    <comment>Multiplier applied to standard rate for express.</comment>
                    <validate>validate-number</validate>
                    <depends>
                        <field id="express_enabled">1</field>
                    </depends>
                </field>
                <field id="min_order_amount" translate="label" type="text" sortOrder="20"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Minimum Order Amount</label>
                    <validate>validate-number validate-zero-or-greater</validate>
                </field>
                <field id="sallowspecific" translate="label" type="select" sortOrder="90"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Ship to Applicable Countries</label>
                    <source_model>Magento\Shipping\Model\Config\Source\Allspecificcountries</source_model>
                </field>
                <field id="specificcountry" translate="label" type="multiselect" sortOrder="91"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Ship to Specific Countries</label>
                    <source_model>Magento\Directory\Model\Config\Source\Country</source_model>
                    <can_be_empty>1</can_be_empty>
                    <depends>
                        <field id="sallowspecific">1</field>
                    </depends>
                </field>
                <field id="sort_order" translate="label" type="text" sortOrder="100"
                       showInDefault="1" showInWebsite="1" showInStore="0">
                    <label>Sort Order</label>
                </field>
            </group>
        </section>
    </system>
</config>
```

Default values in `etc/config.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Store:etc/config.xsd">
    <default>
        <carriers>
            <vendorname_customshipping>
                <active>0</active>
                <title>Custom Shipping</title>
                <standard_title>Standard Shipping</standard_title>
                <standard_rate>9.99</standard_rate>
                <per_item_rate>0</per_item_rate>
                <per_kg_rate>0</per_kg_rate>
                <free_shipping_threshold>0</free_shipping_threshold>
                <express_enabled>0</express_enabled>
                <express_title>Express Shipping</express_title>
                <express_multiplier>2</express_multiplier>
                <min_order_amount>0</min_order_amount>
                <sallowspecific>0</sallowspecific>
                <sort_order>10</sort_order>
                <model>VendorName\CustomShipping\Model\Carrier\CustomCarrier</model>
            </vendorname_customshipping>
        </carriers>
    </default>
</config>
```

## Tracking Information

### Implementing Tracking

Add tracking support by implementing `isTrackingAvailable()` and `getTracking()`:

```php
public function isTrackingAvailable(): bool
{
    return true;
}

public function getTracking(string $trackingNumber): \Magento\Shipping\Model\Tracking\Result
{
    $result = $this->trackFactory->create();

    $tracking = $this->trackStatusFactory->create();
    $tracking->setCarrier($this->_code);
    $tracking->setCarrierTitle($this->getConfigData('title'));
    $tracking->setTracking($trackingNumber);
    $tracking->setUrl($this->getTrackingUrl($trackingNumber));

    // If carrier API provides status information
    $trackingInfo = $this->fetchTrackingFromApi($trackingNumber);
    if ($trackingInfo) {
        $tracking->setDeliveryDate($trackingInfo['delivery_date'] ?? '');
        $tracking->setStatus($trackingInfo['status'] ?? '');
        $tracking->setWeight($trackingInfo['weight'] ?? '');
        $tracking->setSignedBy($trackingInfo['signed_by'] ?? '');
    }

    $result->append($tracking);

    return $result;
}

private function getTrackingUrl(string $trackingNumber): string
{
    return sprintf('https://tracking.example.com/track/%s', $trackingNumber);
}
```

### Adding Tracking Numbers to Shipments

Tracking numbers are added when creating a shipment via the admin panel or programmatically:

```php
$track = $this->trackFactory->create();
$track->setCarrierCode('vendorname_customshipping');
$track->setTitle('Custom Shipping');
$track->setTrackNumber('TRACK123456');

$shipment->addTrack($track);
```

## Multi-Warehouse Shipping

For merchants with multiple warehouses, the carrier must consider inventory locations when calculating rates.

### Magento MSI (Multi-Source Inventory)

Magento 2.3+ includes MSI, which manages inventory across multiple sources. Each source has a physical address. The shipping carrier can use source addresses as origins:

```php
public function collectRates(RateRequest $request): \Magento\Shipping\Model\Rate\Result|bool
{
    // When MSI is active, determine the closest source
    $sources = $this->getSourcesForItems($request->getAllItems());

    foreach ($sources as $source) {
        // Calculate rate from each source
        $rate = $this->calculateRateFromSource($source, $request);
    }

    // Return the best rate (cheapest or fastest)
}
```

## Table Rates

Magento includes a built-in table rate system, but custom carriers can implement their own table-rate logic by storing rate tables in a custom database table:

```php
private function getTableRate(RateRequest $request): ?float
{
    $connection = $this->resource->getConnection();
    $table = $this->resource->getTableName('vendorname_shipping_rates');

    $select = $connection->select()
        ->from($table, ['price'])
        ->where('country_id = ?', $request->getDestCountryId())
        ->where('weight_from <= ?', $request->getPackageWeight())
        ->where('weight_to >= ?', $request->getPackageWeight())
        ->order('price ASC')
        ->limit(1);

    $price = $connection->fetchOne($select);

    return $price !== false ? (float) $price : null;
}
```

## Online Carrier (with Label Generation)

For carriers that support label generation, extend `AbstractCarrierOnline` and implement additional methods:

```php
class OnlineCarrier extends AbstractCarrierOnline implements CarrierInterface
{
    protected $_code = 'vendorname_onlineshipping';

    protected function _doShipmentRequest(
        \Magento\Framework\DataObject $request
    ): \Magento\Framework\DataObject {
        $result = new \Magento\Framework\DataObject();

        // Call carrier API to create shipment and get label
        $apiResponse = $this->callCarrierApi([
            'origin' => $this->getOriginData($request),
            'destination' => $this->getDestinationData($request),
            'packages' => $this->getPackageData($request),
        ]);

        if ($apiResponse['success']) {
            $result->setShippingLabelContent($apiResponse['label_content']);
            $result->setTrackingNumber($apiResponse['tracking_number']);
        } else {
            $result->setErrors($apiResponse['error_message']);
        }

        return $result;
    }

    public function getContainerTypes(\Magento\Framework\DataObject $params = null): array
    {
        return [
            'PACKAGE' => __('Package'),
            'ENVELOPE' => __('Envelope'),
            'PALLET' => __('Pallet'),
        ];
    }
}
```

## Registration in di.xml

Register the carrier model as a shipping method:

```xml
<type name="Magento\Shipping\Model\Config">
    <arguments>
        <argument name="carriers" xsi:type="array">
            <item name="vendorname_customshipping" xsi:type="string">
                VendorName\CustomShipping\Model\Carrier\CustomCarrier
            </item>
        </argument>
    </arguments>
</type>
```
